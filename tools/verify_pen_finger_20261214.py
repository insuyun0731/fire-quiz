#!/usr/bin/env python3
"""갤탭 S펜 필기(fx-pen) — 손가락 스크롤·핀치 복원 / 더블탭 제거 / 펜·손가락 분리 검증.

브라우저·네트워크 없이 두 가지만 한다.
  1) esprima 로 fx.js 전체 구문 검사
  2) quickjs 에 가짜 DOM 을 세우고 fx.js 의 fx-pen IIFE(실제 소스 그대로)를 실행해
     펜 호버/터치 분리, 손가락 통과, 더블탭 무동작, 툴바 버튼 통과를 확인

사용:  python3 tools/verify_pen_finger_20261214.py [fx.js 경로]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import esprima
import quickjs

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "fx.js"


# ── 1) esprima ────────────────────────────────────────────────────────────
def parse_check(src: str) -> tuple[bool, str]:
    try:
        esprima.parseScript(src)
        return True, "fx.js 전체 구문 OK"
    except Exception as e:  # noqa: BLE001
        return False, f"구문 오류: {e}"


# ── 2) fx-pen IIFE 추출 ───────────────────────────────────────────────────
def extract_pen(src: str) -> str:
    head = '(function () {\n  "use strict";\n  if (window.FXPen) return;'
    i = src.index(head)
    j = src.index("{", i)
    depth = 0
    in_s = None
    esc = False
    line_c = False
    blk_c = False
    k = j
    while k < len(src):
        c = src[k]
        n = src[k + 1] if k + 1 < len(src) else ""
        if line_c:
            if c == "\n":
                line_c = False
        elif blk_c:
            if c == "*" and n == "/":
                blk_c = False
                k += 1
        elif in_s:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == in_s:
                in_s = None
        else:
            if c == "/" and n == "/":
                line_c = True
                k += 1
            elif c == "/" and n == "*":
                blk_c = True
                k += 1
            elif c in "\"'`":
                in_s = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return src[i:k + 1] + ")()"
        k += 1
    raise ValueError("fx-pen IIFE 끝을 찾지 못했습니다")


PRELUDE = r"""
// ───────────── 가짜 브라우저 (quickjs 하네스) ─────────────
var __now = 1765700000000;
var __timers = [], __tid = 1;
function setTimeout(fn, ms) { var id = __tid++; __timers.push({ id: id, at: __now + (ms || 0), fn: fn }); return id; }
function clearTimeout(id) { for (var i = 0; i < __timers.length; i++) { if (__timers[i].id === id) { __timers.splice(i, 1); return; } } }
function setInterval(fn, ms) { return setTimeout(fn, ms); }
function clearInterval(id) { clearTimeout(id); }
function requestAnimationFrame(fn) { return setTimeout(fn, 16); }
function cancelAnimationFrame(id) { clearTimeout(id); }
function __runTimers(advance) {
  __now += (advance || 0);
  var guard = 0;
  while (guard++ < 400) {
    var pick = -1;
    for (var i = 0; i < __timers.length; i++) if (__timers[i].at <= __now) { pick = i; break; }
    if (pick < 0) break;
    var t = __timers.splice(pick, 1)[0];
    try { t.fn(); } catch (e) { __errors.push(String(e && e.message || e)); }
  }
}
var __errors = [], __scrollBy = [];
Date.now = function () { return __now; };

function Style() {}
Style.prototype.setProperty = function (k, v) { this[k] = v; };
Style.prototype.removeProperty = function (k) { delete this[k]; };
Style.prototype.getPropertyValue = function (k) { return this[k] == null ? "" : this[k]; };

function hasClass(el, c) { return (" " + (el.className || "") + " ").indexOf(" " + c + " ") >= 0; }
function addClass(el, c) { if (!hasClass(el, c)) el.className = ((el.className || "") + " " + c).trim(); }
function delClass(el, c) {
  el.className = (" " + (el.className || "") + " ").split(" ").filter(function (x) { return x && x !== c; }).join(" ");
}
function classListFor(el) {
  return {
    add: function () { for (var i = 0; i < arguments.length; i++) addClass(el, arguments[i]); },
    remove: function () { for (var i = 0; i < arguments.length; i++) delClass(el, arguments[i]); },
    toggle: function (c, force) {
      var want = (force === undefined) ? !hasClass(el, c) : !!force;
      if (want) addClass(el, c); else delClass(el, c);
      return want;
    },
    contains: function (c) { return hasClass(el, c); }
  };
}

var ALL = [];
function El(tag) {
  this.tagName = String(tag || "div").toUpperCase();
  this.childNodes = [];
  this.parentNode = null;
  this.className = "";
  this.style = new Style();
  this.attrs = {};
  this._ev = {};
  this.hidden = false;
  this.value = "";
  this.innerHTML = "";
  this._text = "";
  this.dataset = {};
  this.width = 0; this.height = 0;
  this.classList = classListFor(this);
  this._rect = { left: 0, top: 0, width: 800, height: 40, right: 800, bottom: 40 };
  ALL.push(this);
}
Object.defineProperty(El.prototype, "children", { get: function () { return this.childNodes; } });
Object.defineProperty(El.prototype, "parentElement", { get: function () { return this.parentNode; } });
Object.defineProperty(El.prototype, "offsetParent", { get: function () { return this.parentNode || null; } });
Object.defineProperty(El.prototype, "isConnected", { get: function () { return true; } });
Object.defineProperty(El.prototype, "textContent", {
  get: function () { return this._text; },
  set: function (v) { this._text = String(v == null ? "" : v); }
});
El.prototype.appendChild = function (n) {
  if (n.parentNode) n.parentNode.removeChild(n);
  n.parentNode = this; this.childNodes.push(n); return n;
};
El.prototype.insertBefore = function (n, ref) {
  if (n.parentNode) n.parentNode.removeChild(n);
  var i = this.childNodes.indexOf(ref);
  if (i < 0) this.childNodes.push(n); else this.childNodes.splice(i, 0, n);
  n.parentNode = this; return n;
};
El.prototype.removeChild = function (n) {
  var i = this.childNodes.indexOf(n);
  if (i >= 0) this.childNodes.splice(i, 1);
  n.parentNode = null; return n;
};
El.prototype.remove = function () { if (this.parentNode) this.parentNode.removeChild(this); };
El.prototype.contains = function (n) { while (n) { if (n === this) return true; n = n.parentNode; } return false; };
El.prototype.setAttribute = function (k, v) {
  this.attrs[k] = String(v);
  if (k === "class") this.className = String(v);
};
El.prototype.getAttribute = function (k) { return this.attrs.hasOwnProperty(k) ? this.attrs[k] : null; };
El.prototype.removeAttribute = function (k) { delete this.attrs[k]; };
El.prototype.addEventListener = function (t, fn) { (this._ev[t] = this._ev[t] || []).push(fn); };
El.prototype.removeEventListener = function () {};
El.prototype.getBoundingClientRect = function () { return this._rect; };
El.prototype.getContext = function () { if (!this._ctx) this._ctx = makeCtx(this); return this._ctx; };
El.prototype.setPointerCapture = function (id) { this._cap = id; };
El.prototype.releasePointerCapture = function () { this._cap = 0; };
El.prototype.focus = function () {};
El.prototype.scrollIntoView = function () {};
El.prototype.setState = function () {};
El.prototype.querySelectorAll = function (sel) {
  var out = [];
  (function walk(n) {
    for (var i = 0; i < n.childNodes.length; i++) {
      var c = n.childNodes[i];
      if (matchesSel(c, sel)) out.push(c);
      walk(c);
    }
  })(this);
  return out;
};
El.prototype.querySelector = function (sel) {
  var l = this.querySelectorAll(sel);
  return l.length ? l[0] : null;
};
El.prototype.matches = function (sel) { return matchesSel(this, sel); };
El.prototype.closest = function (sel) {
  var n = this;
  while (n) { if (n.matches && n.matches(sel)) return n; n = n.parentNode; }
  return null;
};

function matchSimple(el, one) {
  one = String(one || "").trim();
  if (!one) return false;
  if (one.charAt(0) === ".") return hasClass(el, one.slice(1));
  if (one.charAt(0) === "[") return el.attrs.hasOwnProperty(one.slice(1, -1).split("=")[0].trim());
  if (one.charAt(0) === "#") return el.attrs.id === one.slice(1);
  return el.tagName === one.toUpperCase();
}
function matchesSel(el, sel) {
  var parts = String(sel || "").split(",");
  for (var i = 0; i < parts.length; i++) {
    var one = parts[i].trim();
    if (!one) continue;
    var words = one.split(/\s+/);
    var last = words[words.length - 1];
    if (!matchSimple(el, last)) continue;
    var anc = el.parentNode, w = words.length - 2, ok = true;
    while (w >= 0 && anc) { anc = anc.parentNode; }  /* 느슨한 조상 검사: 마지막 조각만 본다 */
    if (ok) return true;
  }
  return false;
}

function makeCtx(cv) {
  var names = ["save", "restore", "setTransform", "resetTransform", "scale", "translate", "rotate",
    "clearRect", "fillRect", "strokeRect", "beginPath", "closePath", "moveTo", "lineTo", "arc",
    "arcTo", "ellipse", "rect", "quadraticCurveTo", "bezierCurveTo", "fill", "stroke", "clip",
    "drawImage", "createLinearGradient", "createRadialGradient", "putImageData", "getImageData",
    "fillText", "strokeText", "measureText", "setLineDash"];
  var o = { canvas: cv, calls: 0 };
  for (var i = 0; i < names.length; i++) {
    (function (n) {
      o[n] = function () {
        o.calls++;
        if (n === "createLinearGradient" || n === "createRadialGradient") return { addColorStop: function () {} };
        if (n === "measureText") return { width: 10 };
        if (n === "getImageData") return { data: [] };
        return undefined;
      };
    })(names[i]);
  }
  return o;
}

// ── 문서 ──
var DOC_LS = [], WIN_LS = [];
var documentElement = new El("html");
var headEl = new El("head");
var bodyEl = new El("body");
documentElement.appendChild(headEl);
documentElement.appendChild(bodyEl);

var document = {
  readyState: "complete",
  documentElement: documentElement,
  head: headEl,
  body: bodyEl,
  createElement: function (t) { return new El(t); },
  createTextNode: function (t) { var n = new El("#text"); n.textContent = t; return n; },
  addEventListener: function (t, fn, cap) { DOC_LS.push({ type: t, fn: fn, cap: !!cap }); },
  removeEventListener: function () {},
  querySelectorAll: function (sel) {
    var out = [];
    for (var i = 0; i < ALL.length; i++) if (matchesSel(ALL[i], sel) && ALL[i] !== documentElement) out.push(ALL[i]);
    return out;
  },
  querySelector: function (sel) {
    var l = document.querySelectorAll(sel);
    return l.length ? l[0] : null;
  },
  getElementById: function (id) {
    for (var i = 0; i < ALL.length; i++) if (ALL[i].id === id || ALL[i].attrs.id === id) return ALL[i];
    return null;
  },
  hits: null,
  elementFromPoint: function () { return document.hits ? document.hits[0] : null; },
  elementsFromPoint: function () { return document.hits || []; }
};

var __store = {};
var localStorage = {
  getItem: function (k) { return __store.hasOwnProperty(k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); },
  removeItem: function (k) { delete __store[k]; }
};

var window = {
  innerWidth: 1200, innerHeight: 1600, devicePixelRatio: 2.5,
  scrollY: 0, pageYOffset: 0,
  addEventListener: function (t, fn) { WIN_LS.push({ type: t, fn: fn }); },
  removeEventListener: function () {},
  getComputedStyle: function (n) {
    return {
      display: n.hidden ? "none" : "block",
      pointerEvents: n.style.pointerEvents || "none",
      touchAction: n.style.touchAction || "pan-x pan-y pinch-zoom",
      bottom: n.style.bottom || "10px",
      top: n.style.top || "auto",
      transform: "none", zoom: "1", opacity: "1", height: "48px", width: "800px"
    };
  },
  scrollBy: function (x, y) { __scrollBy.push([x, y]); window.scrollY += (y || 0); window.pageYOffset = window.scrollY; },
  scrollTo: function () {},
  setTimeout: setTimeout, clearTimeout: clearTimeout,
  requestAnimationFrame: requestAnimationFrame, cancelAnimationFrame: cancelAnimationFrame,
  fetch: function () { return Promise.resolve({ ok: false, json: function () { return Promise.resolve([]); } }); },
  localStorage: localStorage,
  location: { href: "https://example.test/study.html", pathname: "/study.html" }
};
var getComputedStyle = window.getComputedStyle;
var self = window;
var globalThisRef = window;

// ── 이벤트 디스패치 ──
function mkEvent(type, p) {
  var e = {
    type: type,
    pointerType: p.pointerType || "pen",
    clientX: p.x == null ? 100 : p.x,
    clientY: p.y == null ? 200 : p.y,
    button: p.button == null ? 0 : p.button,
    buttons: p.buttons == null ? 1 : p.buttons,
    pointerId: p.id == null ? 7 : p.id,
    pressure: 0.5,
    target: p.target || null,
    relatedTarget: p.relatedTarget || null,
    defaultPrevented: false,
    stopped: false,
    preventDefault: function () { this.defaultPrevented = true; },
    stopPropagation: function () { this.stopped = true; }
  };
  return e;
}
function dispatch(type, p) {
  p = p || {};
  var target = p.target || bodyEl;
  var e = mkEvent(type, p);
  e.target = target;
  for (var i = 0; i < DOC_LS.length; i++) {
    if (DOC_LS[i].type !== type) continue;
    DOC_LS[i].fn(e);
  }
  if (!e.stopped && target._ev && target._ev[type]) {
    var ls = target._ev[type].slice();
    for (var j = 0; j < ls.length; j++) ls[j](e);
  }
  return e;
}
"""
TESTS = r"""
var R = [];
function fail(msg) { throw new Error(msg); }
function T(name, fn) {
  var before = __errors.length;
  try {
    var detail = fn();
    var errs = __errors.slice(before);
    if (errs.length) throw new Error("ERR " + errs.join(";"));
    R.push({ name: name, ok: true, detail: detail || "" });
  } catch (e) {
    R.push({ name: name, ok: false, detail: String(e && e.message || e) });
  }
}

var canvasEl = null, panel = null, para = null, barEl = null;
var lay = document.querySelectorAll(".fx-pen-layer");
if (lay.length) canvasEl = lay[0];

T("부팅 — 필기 모듈이 붙고 캔버스·도구 바가 생겼다", function () {
  if (!window.FXPen) fail("FXPen 없음");
  if (!canvasEl) fail("캔버스 없음");
  barEl = document.querySelectorAll(".fx-pen-bar")[0] || null;
  panel = document.querySelectorAll(".round-panel")[0] || null;
  para = panel ? panel.querySelectorAll("p")[0] : null;
  if (!panel || !para) fail("교안 구조 없음");
  if (!barEl) fail("도구 바 없음");
  return "캔버스 · 도구 바(버튼 " + document.querySelectorAll(".fx-pen-t").length + "개) · 교안 회차 r1";
});

/* 실제 브라우저처럼 — 레이어가 펜을 받고 있으면 캔버스가 그 이벤트를 받는다(hit test) */
/* 2026-12-14(4차): 레이어가 펜을 받는 조건은 이제 "필기 모드 ON"(.live) 이다. */
function tgt(pref) { return canvasEl.classList.contains("live") ? canvasEl : pref; }
function penDown(x, y, opt) { opt = opt || {}; return dispatch("pointerdown", { pointerType: opt.type || "pen", x: x, y: y, buttons: opt.buttons == null ? 1 : opt.buttons, target: opt.target || tgt(para) }); }
function penMove(x, y, opt) { opt = opt || {}; return dispatch("pointermove", { pointerType: opt.type || "pen", x: x, y: y, buttons: 1, target: opt.target || tgt(para) }); }
function penUp(x, y, opt) { opt = opt || {}; return dispatch("pointerup", { pointerType: opt.type || "pen", x: x, y: y, buttons: 0, target: opt.target || tgt(para) }); }

T("기본 상태 — 필기 모드 OFF 면 레이어는 손을 받지 않는다", function () {
  if (canvasEl.classList.contains("live")) fail("처음부터 .live 가 붙어 있다");
  var css = document.getElementById("fxPenCss");
  if (!css) fail("필기 CSS 가 주입되지 않았다");
  if (css.textContent.indexOf(".fx-pen-layer.live{pointer-events:auto;touch-action:none") < 0)
    fail("(4차) 규칙 .live = pointer-events:auto/touch-action:none 이 CSS 에 없다");
  return ".live 없음 · CSS 에 .fx-pen-layer.live{pointer-events:auto;touch-action:none}";
});

T("필기 모드 OFF — 펜 더블탭은 아무 일도 하지 않는다(삼성노트 단축키 충돌 제거)", function () {
  window.FXPen.off();
  __runTimers(30);
  for (var n = 0; n < 2; n++) {
    penDown(300, 300, { target: para });
    penUp(300, 300, { target: para });
    __runTimers(120);
  }
  if (window.FXPen.isOn()) fail("더블탭에 필기 모드가 켜졌다");
  if (window.FXPen.count("r1") !== 0) fail("더블탭으로 획이 그려졌다");
  return "두 번 탭(간격 120ms) → 필기 모드 OFF 유지 · 획 0";
});

T("필기 모드 OFF — 배럴(사이드) 버튼 누른 채 톡 은 보조로 남아 있다", function () {
  dispatch("pointerover", { pointerType: "pen", x: 320, y: 320, buttons: 2, target: para });
  var d = penDown(320, 320, { target: para });
  var on = window.FXPen.isOn();
  penUp(320, 320, { target: para });
  if (!on) fail("배럴 톡 으로 필기 모드가 켜지지 않았다");
  if (!d.defaultPrevented) fail("배럴 톡 의 pointerdown 을 잡지 않았다(우클릭 메뉴가 뜰 수 있음)");
  return "배럴 톡 → 필기 모드 ON + 지우개 · 우클릭 차단";
});

T("필기 모드 ON — 레이어가 늘 손을 받는다(호버 없이 닿는 S펜 기준)", function () {
  window.FXPen.on();
  __runTimers(30);
  if (!canvasEl.classList.contains("live")) fail(".live 가 없다 — 레이어가 손을 안 받는다");
  if (!canvasEl.classList.contains("pen-arm")) fail(".pen-arm 동기화 실패");
  return ".live + .pen-arm → CSS 로 pointer-events:auto · touch-action:none";
});

T("S펜 — 호버 없이 닿아도 첫 획부터 그려지고 화면은 스크롤되지 않는다", function () {
  var before = window.FXPen.count("r1");
  var sb = __scrollBy.length;
  var down = penDown(500, 600, { target: para });
  if (!down.defaultPrevented) fail("펜 pointerdown 을 이어받지 않았다(preventDefault 없음)");
  for (var i = 1; i <= 4; i++) penMove(500 + i * 12, 600 + i * 6);
  penUp(548, 624);
  __runTimers(40);
  var after = window.FXPen.count("r1");
  if (after !== before + 1) fail("획이 저장되지 않았다: " + before + " → " + after);
  if (__scrollBy.length !== sb) fail("펜으로 긋는 동안 화면이 스크롤됐다");
  return "down → 획 1개 저장 · scrollBy 0회";
});

T("손가락 한 개 — 긋지 않고 세로로 스크롤한다(우리가 scrollBy 로 직접)", function () {
  __runTimers(400);            /* 펜을 떼고 0.3초 지난 뒤 — 손바닥 보호 구간 밖 */
  var strokes = window.FXPen.count("r1");
  var y0 = window.scrollY;
  dispatch("pointerdown", { pointerType: "touch", x: 410, y: 700, buttons: 1, id: 11, target: canvasEl });
  for (var i = 1; i <= 4; i++) dispatch("pointermove", { pointerType: "touch", x: 410, y: 700 - i * 25, buttons: 1, id: 11, target: canvasEl });
  dispatch("pointerup", { pointerType: "touch", x: 410, y: 600, buttons: 0, id: 11, target: canvasEl });
  if (window.FXPen.count("r1") !== strokes) fail("손가락으로 획이 그려졌다");
  if (window.scrollY <= y0) fail("손가락 스크롤이 움직이지 않았다: " + y0 + " → " + window.scrollY);
  return "scrollY " + y0 + " → " + window.scrollY + " · 획 그대로";
});

T("두 손가락 이상 — 아무것도 하지 않는다(스크롤·확대 없음)", function () {
  var y0 = window.scrollY, z0 = window.FXPen.zoom();
  dispatch("pointerdown", { pointerType: "touch", x: 400, y: 600, buttons: 1, id: 21, target: canvasEl });
  dispatch("pointerdown", { pointerType: "touch", x: 600, y: 600, buttons: 1, id: 22, target: canvasEl });
  for (var i = 1; i <= 3; i++) {
    dispatch("pointermove", { pointerType: "touch", x: 400, y: 600 - i * 20, buttons: 1, id: 21, target: canvasEl });
    dispatch("pointermove", { pointerType: "touch", x: 600, y: 600 - i * 20, buttons: 1, id: 22, target: canvasEl });
  }
  dispatch("pointerup", { pointerType: "touch", x: 400, y: 540, buttons: 0, id: 21, target: canvasEl });
  dispatch("pointerup", { pointerType: "touch", x: 600, y: 540, buttons: 0, id: 22, target: canvasEl });
  if (window.scrollY !== y0) fail("두 손가락에 스크롤이 움직였다: " + y0 + " → " + window.scrollY);
  if (window.FXPen.zoom() !== z0) fail("두 손가락에 배율이 바뀌었다");
  return "scrollY " + y0 + " 유지 · 배율 " + z0 + " 유지";
});

T("긋는 중에는 손바닥이 와도 획이 끊기지 않는다", function () {
  var before = window.FXPen.count("r1");
  penDown(300, 700, { target: para });
  penMove(330, 710);
  dispatch("pointerdown", { pointerType: "touch", x: 320, y: 760, buttons: 1, id: 31, target: canvasEl });
  dispatch("pointermove", { pointerType: "touch", x: 320, y: 640, buttons: 1, id: 31, target: canvasEl });
  dispatch("pointerup", { pointerType: "touch", x: 320, y: 640, buttons: 0, id: 31, target: canvasEl });
  penMove(360, 720);
  penUp(360, 720);
  __runTimers(40);
  if (window.FXPen.count("r1") !== before + 1) fail("펜 획이 저장되지 않았다(손바닥에 끊김)");
  return "펜 획 +1 · 손바닥 터치는 스크롤·획 없음";
});

T("손을 뗀 뒤에도 레이어는 계속 펜을 받는다(다음 획이 바로 그려진다)", function () {
  __runTimers(3000);
  if (!canvasEl.classList.contains("live")) fail("3초 뒤 .live 가 사라졌다");
  var before = window.FXPen.count("r1");
  penDown(420, 520, { target: para });
  penMove(450, 530);
  penUp(450, 530);
  __runTimers(40);
  if (window.FXPen.count("r1") !== before + 1) fail("두 번째 획이 안 그려졌다");
  return "3초 뒤에도 .live · 획 +1";
});

T("캔버스에 touch 리스너가 없다(브라우저 기본 제스처와 싸우지 않는다)", function () {
  var ev = canvasEl._ev || {};
  var bad = ["touchstart", "touchmove", "touchend"].filter(function (t) { return ev[t] && ev[t].length; });
  if (bad.length) fail("캔버스에 touch 리스너가 남아 있다: " + bad.join(","));
  return "캔버스 touch 리스너 0";
});

T("툴바 ✏️ 펜·🧽 지우개·📌 포스트잇 버튼은 펜으로 눌러도 페이지로 간다", function () {
  var btns = document.querySelectorAll(".fx-pen-t");
  if (!btns.length) fail("도구 바 버튼을 찾지 못했다");
  var target = btns[0];
  var before = window.FXPen.count("r1");
  var e = dispatch("pointerdown", { pointerType: "pen", x: 600, y: 1500, buttons: 1, target: target });
  var after = window.FXPen.count("r1");
  dispatch("pointerup", { pointerType: "pen", x: 600, y: 1500, buttons: 0, target: target });
  if (e.defaultPrevented) fail("툴바 버튼 pointerdown 을 가로챘다");
  if (after !== before) fail("툴바 버튼을 누르다 획이 생겼다");
  if (!target.closest(".fx-pen-bar")) fail("버튼이 .fx-pen-bar 안에 없다");
  return "버튼 " + btns.length + "개 · 펜 탭이 버튼으로 전달";
});

T("필기 모드를 끄면 레이어가 손을 놓는다", function () {
  window.FXPen.on();
  __runTimers(20);
  if (!canvasEl.classList.contains("live")) fail("on 인데 .live 가 없다");
  window.FXPen.off();
  __runTimers(20);
  if (canvasEl.classList.contains("live")) fail("off 뒤에도 .live 가 남아 있다");
  return "on → .live · off → .live 없음(손 통과)";
});

T("플로팅 ✏️ 필기 단추 — 필기 모드가 꺼져 있을 때만 보인다", function () {
  var f = document.querySelector(".fx-pen-float");
  if (!f) fail("플로팅 단추가 없다");
  window.FXPen.off(); __runTimers(20);
  var shown = f.classList.contains("on");
  window.FXPen.on(); __runTimers(20);
  var onShown = f.classList.contains("on");
  window.FXPen.off(); __runTimers(20);
  var back = f.classList.contains("on");
  if (!shown) fail("필기 모드 OFF 인데 단추가 안 보인다");
  if (onShown) fail("필기 모드 ON 인데 단추가 남아 있다(도구 바와 겹침)");
  if (!back) fail("필기 모드를 끄면 단추가 돌아와야 한다");
  return "OFF → 보임 · ON → 숨김 · OFF → 다시 보임";
});

JSON.stringify({ errors: __errors, results: R });
"""


def main() -> int:
    src = SRC.read_text(encoding="utf-8")
    ok, msg = parse_check(src)
    print(("[OK] " if ok else "[FAIL] ") + msg)
    if not ok:
        return 1

    pen = extract_pen(src)
    ctx = quickjs.Context()
    ctx.eval(PRELUDE)
    # 문서 구조 — 교안 한 회차
    ctx.eval(
        r"""
        (function () {
          var container = new El("div"); container.className = "container";
          var panel = new El("div"); panel.className = "round-panel";
          panel.setAttribute("data-round-id", "r1");
          panel._rect = { left: 0, top: 0, width: 800, height: 1600, right: 800, bottom: 1600 };
          var sec = new El("div"); sec.className = "ch-sec";
          sec._rect = { left: 0, top: 0, width: 800, height: 200, right: 800, bottom: 200 };
          var p = new El("p"); p.textContent = "테스트 문단 — 필기 대상 블록";
          p._rect = { left: 40, top: 100, width: 720, height: 60, right: 760, bottom: 160 };
          document.body.appendChild(container);
          container.appendChild(panel);
          panel.appendChild(sec);
          panel.appendChild(p);
          document.hits = [p];
        })();
        """
    )
    ctx.eval(pen)
    out = ctx.eval(TESTS)
    data = json.loads(out)

    bad = [r for r in data["results"] if not r["ok"]]
    for r in data["results"]:
        print(("[OK]  " if r["ok"] else "[FAIL]") + " " + r["name"])
        if r["detail"]:
            print("       " + r["detail"])
    if data.get("errors"):
        print("\n하네스에서 잡힌 오류:")
        for e in data["errors"]:
            print(" - " + e)
    print()
    print("결과: %d/%d 통과" % (len(data["results"]) - len(bad), len(data["results"])))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
