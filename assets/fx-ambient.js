/* ============================================================
   집중 배경음 (fx-ambient.js) — 공부 페이지 상단 칩
   ------------------------------------------------------------
   · 외부 음원 파일 없이 Web Audio API 로 실시간 합성한다.
     (네트워크 지연 0 · 오프라인 동작 · 저작권 걱정 없음)
   · ⚙️ 세 가지 소리
       🌧️ 빗소리 — 브라운 노이즈 기반 잔잔한 비 + 간헐적 빗방울
       🎹 로파이  — 따뜻한 일렉트릭 피아노 코드 루프 + 아날로그 온기
       🔥 모닥불  — 낮은 저역 럼블 + 장작 타닥거림
   · 상단 칩 [🎧 ▶ | ▾]
       본체 = 즉시 재생/정지 토글,  ▾ = 종류·볼륨 패널
   · 페이지 안의 <audio>/<video> 가 재생되면 배경음을 자동으로 멈춘다.
   · 고른 종류·볼륨은 localStorage(fx_ambient_v1) 에 남는다.
   ------------------------------------------------------------
   2026-12-10 · study.html 전용(공용 위젯) ?v=1
   ============================================================ */
(function () {
  "use strict";
  if (window.FXAmbient) return;                 /* 두 번 불러도 한 번만 */

  var LS_KEY = "fx_ambient_v1";
  var KINDS = [
    { id: "rain", label: "빗소리", emoji: "🌧️" },
    { id: "lofi", label: "로파이", emoji: "🎹" },
    { id: "fire", label: "모닥불", emoji: "🔥" }
  ];

  var state = { kind: "rain", vol: 0.35, playing: false, autoPaused: false };
  var NOTE_IDLE = "라디오나 영상이 재생되면 배경음은 잠시 멈춰요.";
  var NOTE_AUTO = "라디오가 재생 중이라 배경음을 멈춰 두었어요.";

  /* ── 저장된 설정 ─────────────────────────────────────────── */
  (function load() {
    try {
      var raw = localStorage.getItem(LS_KEY);
      if (!raw) return;
      var o = JSON.parse(raw);
      if (o && typeof o === "object") {
        if (KINDS.some(function (k) { return k.id === o.kind; })) state.kind = o.kind;
        var v = Number(o.vol);
        if (isFinite(v)) state.vol = Math.min(1, Math.max(0, v));
      }
    } catch (e) {}
  })();

  function save() {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify({ kind: state.kind, vol: Math.round(state.vol * 100) / 100 }));
    } catch (e) {}
  }

  function kindMeta(id) {
    for (var i = 0; i < KINDS.length; i++) if (KINDS[i].id === id) return KINDS[i];
    return KINDS[0];
  }

  /* ── 오디오 엔진 ─────────────────────────────────────────── */
  var engine = { ctx: null, master: null, analyser: null, scene: null, buffers: {}, lofi: null, lofiQueue: null };
  var token = 0;

  function ensureCtx() {
    if (!engine.ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { engine.ctx = new AC(); } catch (e) { return null; }
      engine.master = engine.ctx.createGain();
      engine.master.gain.value = 0;
      engine.analyser = engine.ctx.createAnalyser();
      engine.analyser.fftSize = 2048;
      engine.master.connect(engine.analyser);
      engine.analyser.connect(engine.ctx.destination);
    }
    if (engine.ctx.state === "suspended") { try { engine.ctx.resume(); } catch (e) {} }
    return engine.ctx;
  }

  function gainForVol(v) {
    /* 0~1 → 체감 볼륨. 100% 도 과하지 않게(0.9) 두고, 작은 쪽은 급히 줄인다. */
    return Math.pow(Math.min(1, Math.max(0, v)), 1.5) * 0.9;
  }

  function rampTo(param, value, sec) {
    var ctx = engine.ctx;
    if (!ctx || !param) return;
    var t = ctx.currentTime;
    try {
      param.cancelScheduledValues(t);
      param.setValueAtTime(param.value, t);
      param.linearRampToValueAtTime(value, t + Math.max(0.01, sec));
    } catch (e) { param.value = value; }
  }

  /* ── 노이즈 버퍼(이음매 없이 반복) ───────────────────────────
     끝과 처음 값을 짧게 섞어 두어, 8초마다 '툭' 하는 이음매가 없다. */
  function noiseBuffer(ctx, seconds, channels) {
    var sr = ctx.sampleRate;
    var n = Math.max(1024, Math.floor(sr * seconds));
    var fade = Math.min(Math.floor(sr * 0.1), Math.floor(n / 4));
    var buf = ctx.createBuffer(channels || 1, n, sr);
    for (var ch = 0; ch < buf.numberOfChannels; ch++) {
      var d = buf.getChannelData(ch);
      var last = 0;
      for (var i = 0; i < n; i++) {
        var w = Math.random() * 2 - 1;
        last = (last + 0.02 * w) / 1.02;        /* 브라운 노이즈 */
        d[i] = last * 3.4;
      }
      for (var j = 0; j < fade; j++) {
        var t = j / fade;
        d[j] = d[j] * t + d[n - fade + j] * (1 - t);
      }
    }
    return buf;
  }

  function whiteBuffer(ctx, seconds) {
    var sr = ctx.sampleRate;
    var n = Math.floor(sr * seconds);
    var buf = ctx.createBuffer(1, n, sr);
    var d = buf.getChannelData(0);
    for (var i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    return buf;
  }

  function brown(ctx) {
    if (!engine.buffers.brown) engine.buffers.brown = noiseBuffer(ctx, 8, 2);
    return engine.buffers.brown;
  }
  function white(ctx) {
    if (!engine.buffers.white) engine.buffers.white = whiteBuffer(ctx, 1);
    return engine.buffers.white;
  }

  function panner(ctx, pan) {
    if (!ctx.createStereoPanner) return null;
    var p = ctx.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, pan));
    return p;
  }

  /* ── 🌧️ 빗소리 ───────────────────────────────────────────── */
  function buildRain(ctx) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];

    var src = ctx.createBufferSource();
    src.buffer = brown(ctx); src.loop = true;
    var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1750; lp.Q.value = 0.7;
    var body = ctx.createGain(); body.gain.value = 0.62;
    src.connect(lp); lp.connect(body); body.connect(out);

    /* 살짝 다른 속도의 층 — 같은 버퍼를 겹쳐 두면 비가 '지나가는' 느낌이 난다 */
    var src2 = ctx.createBufferSource();
    src2.buffer = src.buffer; src2.loop = true; src2.playbackRate.value = 1.27;
    var bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 860; bp.Q.value = 0.65;
    var mid = ctx.createGain(); mid.gain.value = 0.34;
    src2.connect(bp); bp.connect(mid); mid.connect(out);

    /* 아주 느린 숨결 — 필터가 천천히 열렸다 닫힌다 */
    var lfo = ctx.createOscillator(); lfo.frequency.value = 0.06;
    var lfoAmt = ctx.createGain(); lfoAmt.gain.value = 340;
    lfo.connect(lfoAmt); lfoAmt.connect(lp.frequency);

    src.start(0); src2.start(0); lfo.start();
    nodes.push(src, src2, lfo);

    function drop() {
      var t = ctx.currentTime + 0.01;
      var o = ctx.createOscillator(); o.type = "sine";
      var f = 760 + Math.random() * 1500;
      o.frequency.setValueAtTime(f, t);
      o.frequency.exponentialRampToValueAtTime(f * 0.58, t + 0.09);
      var g = ctx.createGain();
      var peak = 0.012 + Math.random() * 0.032;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(peak, t + 0.004);
      g.gain.exponentialRampToValueAtTime(0.00005, t + 0.1 + Math.random() * 0.09);
      var p = panner(ctx, Math.random() * 1.4 - 0.7);
      o.connect(g);
      if (p) { g.connect(p); p.connect(out); } else g.connect(out);
      o.start(t); o.stop(t + 0.32);
    }
    timers.push(setInterval(function () {
      if (Math.random() < 0.58) drop();
    }, 210));

    return {
      kind: "rain", out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── 🔥 모닥불 ───────────────────────────────────────────── */
  function buildFire(ctx) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];

    var buf = brown(ctx);
    var rumble = ctx.createBufferSource(); rumble.buffer = buf; rumble.loop = true;
    var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 300; lp.Q.value = 0.9;
    var rg = ctx.createGain(); rg.gain.value = 0.72;
    rumble.connect(lp); lp.connect(rg); rg.connect(out);

    var air = ctx.createBufferSource(); air.buffer = buf; air.loop = true; air.playbackRate.value = 0.71;
    var lp2 = ctx.createBiquadFilter(); lp2.type = "lowpass"; lp2.frequency.value = 150;
    var ag = ctx.createGain(); ag.gain.value = 0.5;
    air.connect(lp2); lp2.connect(ag); ag.connect(out);

    rumble.start(0); air.start(0);
    nodes.push(rumble, air);

    function crackle(big) {
      var t = ctx.currentTime + 0.005;
      var s = ctx.createBufferSource();
      s.buffer = white(ctx);
      var band = ctx.createBiquadFilter();
      band.type = "bandpass";
      band.frequency.value = big ? 380 + Math.random() * 420 : 900 + Math.random() * 2300;
      band.Q.value = big ? 1.0 : 1.5;
      var g = ctx.createGain();
      var dur = big ? 0.09 + Math.random() * 0.08 : 0.018 + Math.random() * 0.05;
      var peak = big ? 0.05 + Math.random() * 0.1 : 0.025 + Math.random() * 0.11;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(peak, t + 0.003);
      g.gain.exponentialRampToValueAtTime(0.00004, t + dur);
      var p = panner(ctx, Math.random() * 1.2 - 0.6);
      s.connect(band); band.connect(g);
      if (p) { g.connect(p); p.connect(out); } else g.connect(out);
      s.start(t, Math.random() * 0.6, dur + 0.05);
      try { s.stop(t + dur + 0.06); } catch (e) {}
    }
    timers.push(setInterval(function () {
      var r = Math.random();
      if (r < 0.09) crackle(true);
      else if (r < 0.46) crackle(false);
    }, 170));

    return {
      kind: "fire", out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── 🎹 로파이 ───────────────────────────────────────────────
     코드 4마디(19.2초)를 OfflineAudioContext 로 한 번 렌더해 두고
     그 버퍼를 계속 반복한다. 타이머가 없어 화면이 꺼져도 끊기지 않는다. */
  var CHORDS = [
    { notes: [50, 53, 57, 60, 64], pan: -0.18 },  /* Dm9  */
    { notes: [46, 50, 53, 57], pan: 0.12 },       /* B♭maj7 */
    { notes: [43, 46, 50, 53], pan: -0.1 },       /* Gm7  */
    { notes: [45, 48, 52, 55], pan: 0.16 }        /* Am7  */
  ];
  var BAR = 4.8;

  function epNote(of, dest, send, t, midi, dur, amp, pan) {
    var f = 440 * Math.pow(2, (midi - 69) / 12);
    var env = of.createGain();
    /* 일렉트릭 피아노 — 때리자마자 살짝 부풀었다가, 길게 숨을 죽이며 남는다.
       (0.035초 만에 뚝 떨어지는 감쇠로 두면 마디 대부분이 정적이라
        '딩-…-딩-…' 사이가 비어 버린다 → 중간음을 오래 붙잡아 준다) */
    env.gain.setValueAtTime(0.0001, t);
    env.gain.linearRampToValueAtTime(amp, t + 0.05);
    env.gain.exponentialRampToValueAtTime(amp * 0.6, t + Math.min(0.7, dur * 0.2));
    env.gain.exponentialRampToValueAtTime(amp * 0.32, t + dur * 0.8);
    env.gain.exponentialRampToValueAtTime(amp * 0.09, t + dur - 0.22);
    env.gain.exponentialRampToValueAtTime(0.0005, t + dur);

    var lp = of.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 2350; lp.Q.value = 0.4;
    var p = of.createStereoPanner ? of.createStereoPanner() : null;
    env.connect(lp);
    if (p) {
      p.pan.value = pan;
      lp.connect(p); p.connect(dest);
      if (send) p.connect(send);
    } else {
      lp.connect(dest);
      if (send) lp.connect(send);
    }

    var o1 = of.createOscillator(); o1.type = "sine"; o1.frequency.value = f;
    var o2 = of.createOscillator(); o2.type = "triangle"; o2.frequency.value = f; o2.detune.value = 6;
    var g2 = of.createGain(); g2.gain.value = 0.26;
    o1.connect(env); o2.connect(g2); g2.connect(env);

    var o3 = of.createOscillator(); o3.type = "sine"; o3.frequency.value = f * 2.002;
    var g3 = of.createGain(); g3.gain.value = 0.07;
    o3.connect(g3); g3.connect(env);

    var end = t + dur + 0.04;
    [o1, o2, o3].forEach(function (o) { o.start(t); o.stop(end); });
  }

  function renderLofi(ctx) {
    var OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    if (!OAC) return null;
    var sr = 44100;
    var total = BAR * CHORDS.length;
    var off = new OAC(2, Math.round(sr * total), sr);

    var out = off.createGain();
    out.gain.value = 0.62;
    /* 마지막 0.7초는 조용히 닫아, 반복 지점이 '숨 고르는' 자리가 되게 */
    out.gain.setValueAtTime(0.62, Math.max(0, total - 0.7));
    out.gain.linearRampToValueAtTime(0.0001, total);
    out.connect(off.destination);

    var lp = off.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 2050; lp.Q.value = 0.45;
    lp.connect(out);

    var trem = off.createGain(); trem.gain.value = 1; trem.connect(lp);
    var lfo = off.createOscillator(); lfo.frequency.value = 0.41;
    var lfoAmt = off.createGain(); lfoAmt.gain.value = 0.055;
    lfo.connect(lfoAmt); lfoAmt.connect(trem.gain);
    lfo.start(0); lfo.stop(total);

    var delay = off.createDelay(1.2); delay.delayTime.value = 0.36;
    var fb = off.createGain(); fb.gain.value = 0.28;
    delay.connect(fb); fb.connect(delay);
    var wet = off.createGain(); wet.gain.value = 0.2;
    delay.connect(wet); wet.connect(trem);

    for (var b = 0; b < CHORDS.length; b++) {
      var t0 = b * BAR;
      var chord = CHORDS[b];
      /* 다음 마디 첫 음 위로 조금 겹쳐 숨을 이어 준다 — 마디 사이가 비면
         '띄엄띄엄' 들려 공부에 방해가 된다 */
      epNote(off, trem, delay, t0, chord.notes[0] - 12, BAR + 0.4, 0.22, chord.pan * 0.4);
      for (var i = 0; i < chord.notes.length; i++) {
        epNote(off, trem, delay, t0 + i * 0.045, chord.notes[i], BAR + 0.4 - i * 0.05, 0.085, chord.pan + (i % 2 ? 0.18 : -0.18));
      }
    }

    return off.startRendering();
  }

  function getLofi(ctx, cb) {
    if (engine.lofi) { cb(engine.lofi); return; }
    if (engine.lofiQueue) { engine.lofiQueue.push(cb); return; }
    engine.lofiQueue = [cb];
    var p = renderLofi(ctx);
    if (!p) { var q = engine.lofiQueue; engine.lofiQueue = null; q.forEach(function (f) { f(null); }); return; }
    p.then(function (buf) {
      engine.lofi = buf;
      var q = engine.lofiQueue || [];
      engine.lofiQueue = null;
      q.forEach(function (f) { f(buf); });
    }).catch(function () {
      var q = engine.lofiQueue || [];
      engine.lofiQueue = null;
      q.forEach(function (f) { f(null); });
    });
  }

  function buildLofi(ctx, buf) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];

    if (buf) {
      var src = ctx.createBufferSource();
      src.buffer = buf; src.loop = true;
      src.connect(out); src.start(0);
      nodes.push(src);
    }

    /* 바이닐 — 아주 옅은 잡음 + 이따금 '톡' */
    var hiss = ctx.createBufferSource();
    hiss.buffer = brown(ctx); hiss.loop = true;
    var hp = ctx.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 2800;
    var hg = ctx.createGain(); hg.gain.value = 0.022;
    hiss.connect(hp); hp.connect(hg); hg.connect(out);
    hiss.start(0);
    nodes.push(hiss);

    function pop() {
      var t = ctx.currentTime + 0.005;
      var s = ctx.createBufferSource(); s.buffer = white(ctx);
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.012 + Math.random() * 0.02, t + 0.002);
      g.gain.exponentialRampToValueAtTime(0.00004, t + 0.02 + Math.random() * 0.03);
      var p = panner(ctx, Math.random() * 1.4 - 0.7);
      s.connect(g);
      if (p) { g.connect(p); p.connect(out); } else g.connect(out);
      s.start(t, Math.random() * 0.8, 0.06);
      try { s.stop(t + 0.07); } catch (e) {}
    }
    timers.push(setInterval(function () { if (Math.random() < 0.34) pop(); }, 720));

    return {
      kind: "lofi", out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── 장면 갈아끼우기 ─────────────────────────────────────── */
  function ensureScene(kind, cb) {
    if (engine.scene && engine.scene.kind === kind) { cb(); return; }
    var ctx = ensureCtx();
    if (!ctx) return;

    var old = engine.scene;
    engine.scene = null;
    if (old) {
      rampTo(old.out.gain, 0, 0.3);
      setTimeout(function () { try { old.stop(); } catch (e) {} }, 420);
    }

    if (kind === "lofi") {
      getLofi(ctx, function (buf) {
        /* 렌더를 기다리는 사이 종류가 바뀌었거나 이미 장면이 있으면 버린다
           (두 번 만들면 소리는 하나만 나고 나머지는 조용히 계속 돌아 배터리만 쓴다) */
        if (state.kind !== kind || engine.scene) return;
        var sc = buildLofi(ctx, buf);
        sc.out.connect(engine.master);
        engine.scene = sc;
        if (!state.playing) {            /* 그새 멈췄으면 만들자마자 정리 */
          try { sc.stop(); } catch (e) {}
          engine.scene = null;
          return;
        }
        cb();
      });
      return;
    }

    var scene = kind === "fire" ? buildFire(ctx) : buildRain(ctx);
    scene.out.connect(engine.master);
    engine.scene = scene;
    cb();
  }

  function syncAudio() {
    token++;
    var my = token;
    if (!state.playing) {
      if (engine.ctx) rampTo(engine.master.gain, 0, 0.28);
      setTimeout(function () {
        if (my !== token || state.playing) return;
        if (engine.scene) { try { engine.scene.stop(); } catch (e) {} engine.scene = null; }
      }, 420);
      return;
    }
    if (!ensureCtx()) { state.playing = false; paint(); return; }
    ensureScene(state.kind, function () {
      if (my !== token || !state.playing) return;
      if (engine.scene) rampTo(engine.scene.out.gain, 1, 0.45);
      rampTo(engine.master.gain, gainForVol(state.vol), 0.7);
    });
  }

  /* ── 화면(칩 + 패널) ─────────────────────────────────────── */
  var wrap = null, pop = null, mainBtn = null, moreBtn = null, volInput = null, volOut = null, kindBtns = [];
  var noteEl = null;
  var miniBtn = null;

  var CSS = [
    ".fxAmb{display:inline-flex;align-items:center;flex:0 0 auto;height:34px;border-radius:12px;",
    "background:linear-gradient(180deg,#FFFFFF,#F1F5FD);border:1.5px solid #DCE4F2;",
    "box-shadow:0 2px 0 #DCE4F2;overflow:hidden;transition:border-color .15s,background .15s,box-shadow .15s;vertical-align:middle}",
    ".fxAmb-main{appearance:none;-webkit-appearance:none;border:0;background:transparent;cursor:pointer;",
    "display:inline-flex;align-items:center;gap:4px;height:100%;padding:0 6px 0 8px;font:inherit;font-size:12px;line-height:1;color:#334155}",
    ".fxAmb-ico{font-size:14px;line-height:1;display:inline-block}",
    ".fxAmb-st{font-size:8.5px;line-height:1;color:#64748B;font-weight:700;letter-spacing:0}",
    ".fxAmb-more{appearance:none;-webkit-appearance:none;border:0;border-left:1px solid #E4EAF5;background:transparent;",
    "cursor:pointer;height:100%;padding:0 6px;font:inherit;font-size:10px;line-height:1;color:#64748B}",
    ".fxAmb-main:hover,.fxAmb-more:hover{background:rgba(37,99,235,.07)}",
    ".fxAmb-main:focus-visible,.fxAmb-more:focus-visible{outline:2px solid #2563EB;outline-offset:-2px}",
    ".fxAmb.on{background:linear-gradient(180deg,#EAF2FF,#DCE8FF);border-color:#93C5FD;box-shadow:0 2px 0 #BFD6FF}",
    ".fxAmb.on .fxAmb-st{color:#1D4ED8}",
    ".fxAmb.on .fxAmb-ico{animation:fxAmbBob 2.8s ease-in-out infinite}",
    "@keyframes fxAmbBob{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.5px)}}",

    ".fxAmb-pop{position:fixed;z-index:120;box-sizing:border-box;padding:12px 13px 11px;border-radius:16px;",
    "background:#FFFFFF;border:1px solid #E4E9F2;color:#16181D;font-family:inherit;",
    "box-shadow:0 18px 42px -18px rgba(16,24,40,.45),0 2px 6px rgba(16,24,40,.08)}",
    ".fxAmb-pop[hidden]{display:none}",
    ".fxAmb-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 9px}",
    ".fxAmb-hd b{font-size:12.5px;font-weight:800;letter-spacing:-.2px}",
    ".fxAmb-x{appearance:none;border:0;background:transparent;cursor:pointer;color:#94A3B8;font-size:12px;",
    "line-height:1;padding:2px 3px;border-radius:6px}",
    ".fxAmb-x:hover{background:#F1F5F9;color:#475569}",
    ".fxAmb-kinds{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}",
    ".fxAmb-kind{display:flex;flex-direction:column;align-items:center;gap:3px;padding:8px 2px 7px;",
    "border:1.5px solid #E4E9F2;border-radius:11px;background:#FFFFFF;font:inherit;font-size:10.5px;",
    "font-weight:800;color:#475569;cursor:pointer;line-height:1.2;transition:border-color .12s,background .12s}",
    ".fxAmb-kind span{font-size:16px;line-height:1}",
    ".fxAmb-kind:hover{border-color:#BFDBFE}",
    ".fxAmb-kind.on{border-color:#93C5FD;background:#EFF6FF;color:#1D4ED8;box-shadow:0 0 0 2px rgba(37,99,235,.08)}",
    ".fxAmb-vol{display:flex;align-items:center;gap:8px;margin-top:11px}",
    ".fxAmb-vol i{font-style:normal;font-size:11px;line-height:1;color:#94A3B8}",
    ".fxAmb-vol input{flex:1;min-width:0;height:24px;accent-color:#2563EB;cursor:pointer}",
    ".fxAmb-vol output{font-size:10.5px;font-weight:800;color:#64748B;min-width:34px;text-align:right;font-variant-numeric:tabular-nums}",
    ".fxAmb-note{margin:9px 0 0;font-size:10px;line-height:1.55;color:#94A3B8}",

    "html[data-theme=dark] .fxAmb{background:linear-gradient(180deg,#2A3B56,#1E293B);border-color:#3B4E6B;box-shadow:0 2px 0 #16233A}",
    "html[data-theme=dark] .fxAmb-main{color:#E2E8F0}",
    "html[data-theme=dark] .fxAmb-st{color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-more{border-left-color:#3B4E6B;color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-main:hover,html[data-theme=dark] .fxAmb-more:hover{background:rgba(96,165,250,.16)}",
    "html[data-theme=dark] .fxAmb.on{background:linear-gradient(180deg,#1E3A8A,#1B326F);border-color:#3B82F6;box-shadow:0 2px 0 #12275C}",
    "html[data-theme=dark] .fxAmb.on .fxAmb-st{color:#BFDBFE}",
    "html[data-theme=dark] .fxAmb-pop{background:#111C2E;border-color:#26354B;color:#E2E8F0}",
    "html[data-theme=dark] .fxAmb-kind{background:#16233A;border-color:#2C3E58;color:#B6C4D8}",
    "html[data-theme=dark] .fxAmb-kind.on{background:#1E3A8A;border-color:#3B82F6;color:#DBEAFE}",
    "html[data-theme=dark] .fxAmb-vol output,html[data-theme=dark] .fxAmb-note{color:#94A3B8}",

    /* 스크롤로 머리말이 화면 밖으로 나가면 왼쪽 아래에 작은 정지 단추 —
       교안을 읽는 중에 위로 올라가지 않고도 배경음을 끌 수 있다 */
    ".fxAmb-mini{position:fixed;left:12px;bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:60;",
    "width:42px;height:42px;border-radius:50%;display:none;place-items:center;cursor:pointer;",
    "border:1.5px solid #60A5FA;background:#FFFFFF;color:#1D4ED8;",
    "font-size:18px;line-height:1;box-shadow:0 8px 20px -8px rgba(37,99,235,.6),0 1px 3px rgba(16,24,40,.2)}",
    ".fxAmb-mini.on{display:grid}",
    ".fxAmb-mini i{position:absolute;right:4px;bottom:4px;font-style:normal;font-size:8px;font-weight:800;",
    "background:#2563EB;color:#fff;border-radius:999px;padding:1px 3px;line-height:1}",
    ".fxAmb-mini:hover{background:#EFF6FF}",
    "html[data-theme=dark] .fxAmb-mini{background:#1E293B;border-color:#3B82F6;color:#DBEAFE}",
    "html[data-theme=dark] .fxAmb-mini:hover{background:#243B5A}",
    "@media (prefers-reduced-motion:reduce){.fxAmb-mini{transition:none}}",
    "@media (max-width:380px){.fxAmb-main{gap:2px;padding:0 5px 0 6px}.fxAmb-st{display:none}}",
    "@media (prefers-reduced-motion:reduce){.fxAmb.on .fxAmb-ico{animation:none}}",
    "@media print{.fxAmb,.fxAmb-pop{display:none!important}}"
  ].join("");

  function injectCss() {
    if (document.getElementById("fxAmbientCss")) return;
    var st = document.createElement("style");
    st.id = "fxAmbientCss";
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function buildPanel() {
    pop = document.createElement("div");
    pop.className = "fxAmb-pop";
    pop.id = "fxAmbPop";
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-label", "집중 배경음 설정");
    pop.hidden = true;

    var hd = document.createElement("div");
    hd.className = "fxAmb-hd";
    var title = document.createElement("b");
    title.textContent = "집중 배경음";
    var x = document.createElement("button");
    x.type = "button";
    x.className = "fxAmb-x";
    x.setAttribute("aria-label", "설정 닫기");
    x.textContent = "✕";
    x.addEventListener("click", function () { closePanel(true); });
    hd.appendChild(title); hd.appendChild(x);

    var kinds = document.createElement("div");
    kinds.className = "fxAmb-kinds";
    kindBtns = KINDS.map(function (k) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "fxAmb-kind";
      b.setAttribute("data-kind", k.id);
      b.setAttribute("aria-pressed", "false");
      var e = document.createElement("span");
      e.setAttribute("aria-hidden", "true");
      e.textContent = k.emoji;
      b.appendChild(e);
      b.appendChild(document.createTextNode(k.label));
      b.addEventListener("click", function () {
        setKind(k.id, true);
      });
      kinds.appendChild(b);
      return b;
    });

    var vol = document.createElement("div");
    vol.className = "fxAmb-vol";
    var ico = document.createElement("i");
    ico.setAttribute("aria-hidden", "true");
    ico.textContent = "🔈";
    volInput = document.createElement("input");
    volInput.type = "range";
    volInput.min = "0"; volInput.max = "100"; volInput.step = "1";
    volInput.setAttribute("aria-label", "배경음 볼륨");
    volOut = document.createElement("output");
    volInput.addEventListener("input", function () {
      setVol(Number(volInput.value) / 100, false);
    });
    volInput.addEventListener("change", function () { save(); });
    vol.appendChild(ico); vol.appendChild(volInput); vol.appendChild(volOut);

    var note = document.createElement("p");
    note.className = "fxAmb-note";
    note.textContent = NOTE_IDLE;
    noteEl = note;

    pop.appendChild(hd); pop.appendChild(kinds); pop.appendChild(vol); pop.appendChild(note);
    document.body.appendChild(pop);
  }

  function placePanel() {
    if (!pop || !wrap) return;
    var r = wrap.getBoundingClientRect();
    var vw = window.innerWidth || document.documentElement.clientWidth;
    var w = Math.min(292, Math.max(240, vw - 20));
    pop.style.width = w + "px";
    var left = Math.min(Math.max(8, r.right - w), vw - w - 8);
    var top = r.bottom + 8;
    pop.style.left = Math.round(left) + "px";
    pop.style.top = Math.round(top) + "px";
    var maxH = Math.max(180, (window.innerHeight || 640) - top - 12);
    pop.style.maxHeight = Math.round(maxH) + "px";
    pop.style.overflowY = "auto";
  }

  function openPanel() {
    if (!pop) return;
    pop.hidden = false;
    moreBtn.setAttribute("aria-expanded", "true");
    placePanel();
    var on = pop.querySelector(".fxAmb-kind.on") || pop.querySelector(".fxAmb-kind");
    if (on) { try { on.focus({ preventScroll: true }); } catch (e) {} }
  }
  function closePanel(refocus) {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (moreBtn) moreBtn.setAttribute("aria-expanded", "false");
    if (refocus && moreBtn) { try { moreBtn.focus({ preventScroll: true }); } catch (e) {} }
  }
  function togglePanel() { if (pop && !pop.hidden) closePanel(true); else openPanel(); }

  function paint() {
    if (!wrap) return;
    var meta = kindMeta(state.kind);
    wrap.classList.toggle("on", state.playing);
    mainBtn.setAttribute("aria-pressed", state.playing ? "true" : "false");
    var label = state.playing
      ? "집중 배경음 끄기 (" + meta.label + " 재생 중)"
      : "집중 배경음 켜기 (" + meta.label + ")";
    mainBtn.setAttribute("aria-label", label);
    mainBtn.setAttribute("title", state.autoPaused && !state.playing
      ? "라디오 재생으로 배경음을 멈췄어요"
      : "집중 배경음 " + (state.playing ? "끄기" : "켜기") + " — " + meta.label);
    var st = mainBtn.querySelector(".fxAmb-st");
    if (st) st.textContent = state.playing ? "⏸" : "▶";
    for (var i = 0; i < kindBtns.length; i++) {
      var on = kindBtns[i].getAttribute("data-kind") === state.kind;
      kindBtns[i].classList.toggle("on", on);
      kindBtns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
    var pct = Math.round(state.vol * 100);
    if (volInput && Number(volInput.value) !== pct) volInput.value = String(pct);
    if (volOut) volOut.textContent = pct + "%";
    if (miniBtn) {
      miniBtn.setAttribute("aria-label", "집중 배경음 끄기 (" + meta.label + " 재생 중)");
      miniBtn.setAttribute("title", "집중 배경음 끄기 — " + meta.label);
    }
    if (noteEl) noteEl.textContent = state.autoPaused && !state.playing ? NOTE_AUTO : NOTE_IDLE;
    updateMini();
  }

  /* 머리말 칩이 화면에서 사라졌고 소리가 나고 있을 때만 왼쪽 아래 단추를 띄운다 */
  function updateMini() {
    if (!miniBtn) return;
    var show = false;
    if (state.playing && wrap && wrap.getBoundingClientRect) {
      show = wrap.getBoundingClientRect().bottom <= 2;
    }
    miniBtn.classList.toggle("on", show);
    miniBtn.setAttribute("aria-hidden", show ? "false" : "true");
    miniBtn.tabIndex = show ? 0 : -1;
  }

  /* ── 조작 ───────────────────────────────────────────────── */
  function setPlaying(on, opts) {
    on = !!on;
    if (state.playing === on) { paint(); return; }
    state.playing = on;
    if (on) state.autoPaused = false;
    else if (opts && opts.auto) state.autoPaused = true;
    paint();
    syncAudio();
  }

  function togglePlay() { setPlaying(!state.playing); }

  function setKind(id, startIfIdle) {
    if (!KINDS.some(function (k) { return k.id === id; })) return;
    var changed = state.kind !== id;
    state.kind = id;
    save();
    if (!state.playing && startIfIdle) {
      setPlaying(true);
      return;
    }
    if (state.playing) {
      if (changed) syncAudio();
    }
    paint();
  }

  function setVol(v, persist) {
    state.vol = Math.min(1, Math.max(0, v));
    if (state.playing && engine.ctx) rampTo(engine.master.gain, gainForVol(state.vol), 0.12);
    paint();
    if (persist !== false) save();
  }

  /* ── 다른 소리(라디오·영상)가 나오면 잠시 멈춤 ─────────────── */
  function isMediaEl(t) {
    return !!t && (t.tagName === "AUDIO" || t.tagName === "VIDEO");
  }
  document.addEventListener("play", function (ev) {
    if (!isMediaEl(ev.target)) return;
    if (state.playing) setPlaying(false, { auto: true });
  }, true);

  /* ── 설치 ───────────────────────────────────────────────── */
  function mount() {
    var host = document.querySelector(".topbar .hub-top") || document.querySelector(".hub-top") || document.querySelector(".topbar-inner");
    if (!host) return false;

    wrap = document.createElement("span");
    wrap.className = "fxAmb";
    wrap.setAttribute("data-fx-ambient", "");

    mainBtn = document.createElement("button");
    mainBtn.type = "button";
    mainBtn.className = "fxAmb-main";
    mainBtn.setAttribute("aria-pressed", "false");
    mainBtn.setAttribute("aria-label", "집중 배경음 켜기");
    mainBtn.innerHTML = '<span class="fxAmb-ico" aria-hidden="true">🎧</span><span class="fxAmb-st" aria-hidden="true">▶</span>';
    mainBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      togglePlay();
    });

    moreBtn = document.createElement("button");
    moreBtn.type = "button";
    moreBtn.className = "fxAmb-more";
    moreBtn.setAttribute("aria-label", "배경음 종류·볼륨 설정");
    moreBtn.setAttribute("aria-haspopup", "dialog");
    moreBtn.setAttribute("aria-expanded", "false");
    moreBtn.setAttribute("title", "배경음 종류·볼륨");
    moreBtn.textContent = "▾";
    moreBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      togglePanel();
    });

    wrap.appendChild(mainBtn);
    wrap.appendChild(moreBtn);

    var theme = host.querySelector("[data-theme-toggle]");
    if (theme && theme.parentNode) theme.parentNode.insertBefore(wrap, theme);
    else host.appendChild(wrap);

    miniBtn = document.createElement("button");
    miniBtn.type = "button";
    miniBtn.className = "fxAmb-mini";
    miniBtn.id = "fxAmbMini";
    miniBtn.setAttribute("aria-hidden", "true");
    miniBtn.setAttribute("aria-label", "집중 배경음 끄기");
    miniBtn.tabIndex = -1;
    miniBtn.innerHTML = '<span aria-hidden="true">🎧</span><i aria-hidden="true">⏸</i>';
    miniBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      setPlaying(false);
    });
    document.body.appendChild(miniBtn);

    buildPanel();
    paint();
    return true;
  }

  document.addEventListener("pointerdown", function (ev) {
    if (!pop || pop.hidden) return;
    if (pop.contains(ev.target)) return;
    if (wrap && wrap.contains(ev.target)) return;
    closePanel(false);
  }, true);

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" || ev.key === "Esc") closePanel(true);
  });

  window.addEventListener("resize", function () {
    if (pop && !pop.hidden) placePanel();
    updateMini();
  });
  window.addEventListener("scroll", function () {
    if (pop && !pop.hidden) closePanel(false);
    updateMini();
  }, { passive: true });

  document.addEventListener("visibilitychange", function () {
    if (!state.playing || !engine.ctx) return;
    if (engine.ctx.state === "suspended") { try { engine.ctx.resume(); } catch (e) {} }
  });

  /* ── 바깥에서도 쓸 수 있는 손잡이 ───────────────────────── */
  window.FXAmbient = {
    play: function () { setPlaying(true); },
    pause: function () { setPlaying(false); },
    toggle: togglePlay,
    kind: function (id) { setKind(id, false); },
    volume: function (v) { setVol(Number(v), true); },
    isPlaying: function () { return state.playing; },
    state: function () {
      return {
        playing: state.playing, kind: state.kind, vol: state.vol,
        autoPaused: state.autoPaused,
        ctx: engine.ctx ? engine.ctx.state : "none",
        scene: engine.scene ? engine.scene.kind : null
      };
    },
    /* 지금 나오는 소리의 크기(RMS) — 검증·진단용 */
    level: function () {
      if (!engine.analyser) return 0;
      var a = new Float32Array(engine.analyser.fftSize);
      engine.analyser.getFloatTimeDomainData(a);
      var s = 0;
      for (var i = 0; i < a.length; i++) s += a[i] * a[i];
      return Math.sqrt(s / a.length);
    },
    mounted: function () { return !!wrap; },
    /* 지금 나오는 소리의 순간 최고치 — 검증·진단용 */
    peak: function () {
      if (!engine.analyser) return 0;
      var a = new Float32Array(engine.analyser.fftSize);
      engine.analyser.getFloatTimeDomainData(a);
      var p = 0;
      for (var i = 0; i < a.length; i++) p = Math.max(p, Math.abs(a[i]));
      return p;
    }
  };

  function boot() {
    injectCss();
    if (!mount()) document.addEventListener("DOMContentLoaded", mount, { once: true });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
})();
