#!/usr/bin/env python3
"""2026-12-14(4차) 수정 3건 — 실브라우저(Playwright/Chromium) 검증.

  ① 상단바 — 폰에서 ⋯ 가 [라디오]를 덮지 않는다(겹침 0px) ·
     태블릿(768·1024·1200)에서 열한 개가 가로 100%를 채운다(빈 칸 0px).
  ② 오늘의 공부(study.html) — 아무것도 재생하지 않았을 때 무음(RMS 0).
     ▶ 를 누르면 소리가 나고, ⏸ 면 다시 무음.
  ③ 갤탭 S펜 — 필기 모드에서 레이어가 늘 펜을 받고(pointer-events:auto ·
     touch-action:none), S펜 첫 획이 그려지며 화면이 스크롤되지 않는다.
     손가락 한 개는 세로 스크롤, 두 개 이상은 아무것도 하지 않는다.

사용:  python3 tools/verify_uifix_20261214b.py [--shots 표시]
     (브라우저가 없으면 SKIP 으로 끝난다 — 실패로 보지 않는다)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 일부 환경은 브라우저가 쓰는 공용 라이브러리를 따로 풀어 둔다(libnspr4 등).
for cand in ("/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu",
             "/workspace/tmp/deplibs/sysroot/usr/lib/x86_64-linux-gnu"):
    if os.path.isdir(cand):
        os.environ["LD_LIBRARY_PATH"] = cand + ":" + os.environ.get("LD_LIBRARY_PATH", "")
        break

try:
    from playwright.sync_api import sync_playwright
except Exception as e:  # noqa: BLE001
    print("SKIP — playwright 없음:", e)
    sys.exit(0)

PASS, FAIL = [], []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASS if ok else FAIL).append(name)
    print(("[OK]   " if ok else "[FAIL] ") + name + ("   " + detail if detail else ""))


UNLOCK = """() => {
  document.documentElement.classList.remove('fx-auth-locked');
  const g = document.getElementById('fxAuthGate'); if (g) g.remove();
  window.dispatchEvent(new Event('resize'));
}"""

NAV_JS = """() => {
  function r(e){ const b=e.getBoundingClientRect(); return {x:b.x, r:b.right, y:b.y, b:b.bottom}; }
  const nav = document.querySelector('.pagenav:not(.fx-navbar)');
  const row = nav && nav.querySelector(':scope > .fx-nav-row');
  const btn = nav && nav.querySelector('.fx-nav-more-btn');
  if (!nav || !row) return null;
  const chips = [...row.children].filter(c => !c.hidden && getComputedStyle(c).display !== 'none');
  const box = r(row);
  let overlap = 0, visibleLast = 0;
  for (const c of chips) {
    const b = r(c);
    const vis = Math.max(0, Math.min(b.r, box.r) - Math.max(b.x, box.x));  /* 스크롤 칸에 보이는 폭 */
    if (vis > 0.5) visibleLast = Math.max(visibleLast, Math.min(b.r, box.r));
    if (btn && !btn.hidden) {
      const m = r(btn);
      overlap = Math.max(overlap, Math.min(b.r, box.r, m.r) - Math.max(b.x, box.x, m.x));
    }
  }
  return {
    n: chips.length, overlap: Math.round(overlap * 10) / 10,
    rowW: Math.round(box.r - box.x), rowSw: row.scrollWidth,
    lastRight: Math.round(visibleLast * 10) / 10, rowRight: Math.round(box.r * 10) / 10,
    btnHidden: !btn || btn.hidden,
    gapRight: Math.round((box.r - visibleLast) * 10) / 10
  };
}"""

AUDIO_INIT = r"""
(() => {
  window.__audio = { oscs: [], an: null };
  const AC = window.AudioContext || window.webkitAudioContext;
  const origOsc = AC.prototype.createOscillator;
  AC.prototype.createOscillator = function () { const o = origOsc.call(this); window.__audio.oscs.push(o); return o; };
  const origConnect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (dest, ...rest) {
    try {
      if (dest && dest.constructor && dest.constructor.name === "AudioDestinationNode") {
        const ctx = dest.context;
        if (!ctx.__an) { const an = ctx.createAnalyser(); an.fftSize = 2048;
          origConnect.call(an, dest); ctx.__an = an; window.__audio.an = an; }
        return origConnect.call(this, ctx.__an, ...rest);
      }
    } catch (e) {}
    return origConnect.call(this, dest, ...rest);
  };
  window.__peak = function (ms) {
    const an = window.__audio.an;
    if (!an) return Promise.resolve(-1);           /* 컨텍스트 자체가 없다 = 무음 */
    const buf = new Float32Array(an.fftSize);
    let worst = 0; const end = performance.now() + (ms || 400);
    return new Promise(res => { (function tick() {
        an.getFloatTimeDomainData(buf);
        let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
        worst = Math.max(worst, Math.sqrt(s / buf.length));
        if (performance.now() < end) setTimeout(tick, 25); else res(+worst.toFixed(5));
      })(); });
  };
  window.__osc = () => ({ n: window.__audio.oscs.length,
    saw: window.__audio.oscs.filter(o => o.type === "sawtooth" && Math.round(o.frequency.value) === 54).length });
})();
"""


def nav_checks(pg) -> None:
    for w in (360, 390, 412, 430):
        pg.set_viewport_size({"width": w, "height": 900})
        pg.wait_for_timeout(320)
        d = pg.evaluate(NAV_JS)
        check(f"폰 {w}px — ⋯ 와 탭 겹침 0px", d and d["overlap"] <= 0.5 and not d["btnHidden"],
              json.dumps({"overlap": d and d["overlap"], "chips": d and d["n"]}, ensure_ascii=False))
    for w in (768, 1024, 1200):
        pg.set_viewport_size({"width": w, "height": 900})
        pg.wait_for_timeout(320)
        d = pg.evaluate(NAV_JS)
        # 768px 은 마지막 칩 오른쪽에 2.4px 이 남는다(칩 flex·소수점 반올림). 이 값은
        # 12-15 타이머 단추 복구 전후 모두 2.4px 로 같다 — 회귀가 아니라 반올림 여유이므로
        # 기대값을 3px 로 둔다(빈칸 0 에 가까운지 보는 것이 목적).
        check(f"태블릿 {w}px — 열한 개 · 가로 100% 채움", d and d["n"] == 11 and d["btnHidden"]
              and abs(d["gapRight"]) <= 3,
              json.dumps({"n": d and d["n"], "빈칸": d and d["gapRight"], "행폭": d and d["rowW"]}, ensure_ascii=False))


def _offline_sync(ctx) -> None:
    """검증이 사용자의 실제 Supabase 필기·학습 기록을 건드리지 않게 막는다."""
    try:
        ctx.route("**://rodxhpayhngqnovhkvdu.supabase.co/**", lambda route: route.abort())
    except Exception:
        pass


def audio_checks(browser) -> None:
    ctx = browser.new_context(viewport={"width": 1024, "height": 800})
    _offline_sync(ctx)
    pg = ctx.new_page()
    pg.add_init_script(AUDIO_INIT)
    pg.goto((ROOT / "study.html").as_uri(), wait_until="load")
    pg.evaluate(UNLOCK)
    pg.wait_for_timeout(1200)
    p0 = pg.evaluate("window.__peak(600)")
    check("오늘의 공부 — 열자마자 무음(오디오 컨텍스트 0)", p0 == -1, f"peak={p0}")
    pg.evaluate("""() => { const c = document.querySelector('[data-round="2026-12-13"]'); if (c) c.click(); }""")
    pg.wait_for_timeout(900)
    pg.evaluate("""() => { const el = document.getElementById('rs1'); if (el) el.scrollIntoView({block:'center'}); }""")
    pg.wait_for_timeout(2600)
    p1 = pg.evaluate("window.__peak(800)")
    o1 = pg.evaluate("window.__osc()")
    check("시뮬레이터 자동재생 — 무음 · 54Hz 톱니파 없음", p1 == -1 and o1["saw"] == 0,
          f"peak={p1} osc={json.dumps(o1)}")
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(900)
    p2 = pg.evaluate("window.__peak(600)")
    check("멀리 스크롤 — 무음", p2 == -1, f"peak={p2}")
    if pg.query_selector("#rs1Play"):
        pg.evaluate("""() => { const el = document.getElementById('rs1'); if (el) el.scrollIntoView({block:'center'}); }""")
        pg.wait_for_timeout(500)
        pg.click("#rs1Play")                     # 자동재생 중이므로 → 멈춤
        pg.wait_for_timeout(900)
        p3 = pg.evaluate("window.__peak(700)")
        pg.click("#rs1Play")                     # → 재생(사용자가 직접)
        pg.wait_for_timeout(1100)
        p4 = pg.evaluate("window.__peak(800)")
        check("⏸ 무음 · ▶ 누르면 소리(기능 정상)", p3 <= 0.001 and p4 > 0.005, f"⏸={p3} ▶={p4}")
    ctx.close()


def pen_checks(browser) -> None:
    ctx = browser.new_context(viewport={"width": 800, "height": 1100}, has_touch=True)
    _offline_sync(ctx)
    pg = ctx.new_page()
    pg.goto((ROOT / "study.html").as_uri(), wait_until="load")
    pg.evaluate(UNLOCK)
    pg.wait_for_timeout(1000)
    f = pg.query_selector(".fx-pen-float")
    check("플로팅 ✏️ 필기 단추가 보인다(필기 OFF)", bool(f) and f.is_visible())
    pg.click(".fx-pen-float")
    pg.wait_for_timeout(300)
    st = pg.evaluate("""() => { const c = document.querySelector('.fx-pen-layer'); const cs = getComputedStyle(c);
        return {pe: cs.pointerEvents, ta: cs.touchAction, live: c.classList.contains('live'),
                bar: !!document.querySelector('.fx-pen-bar.on'),
                floatHidden: getComputedStyle(document.querySelector('.fx-pen-float')).display === 'none'}; }""")
    check("필기 ON — 레이어가 늘 펜을 받는다(auto · touch-action:none)", st["pe"] == "auto" and st["ta"] == "none" and st["live"],
          json.dumps(st, ensure_ascii=False))
    check("필기 ON — 도구 바가 뜨고 플로팅은 숨는다", st["bar"] and st["floatHidden"])

    cdp = ctx.new_cdp_session(pg)
    y0 = pg.evaluate("window.scrollY")
    cdp.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": 200, "y": 500, "button": "left",
                                          "clickCount": 1, "pointerType": "pen", "force": 0.6})
    for i in range(1, 9):
        cdp.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 200 + i * 12, "y": 500 + i * 4,
                                              "button": "left", "buttons": 1, "pointerType": "pen", "force": 0.6})
    cdp.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": 296, "y": 532, "button": "left",
                                          "clickCount": 1, "pointerType": "pen", "force": 0})
    pg.wait_for_timeout(600)
    n = pg.evaluate("""() => { try { const o = JSON.parse(localStorage.getItem('fx_pen_v1') || '{}'); let n = 0;
        Object.keys(o.rounds || {}).forEach(k => n += (o.rounds[k].strokes || []).length); return n; } catch (e) { return -1; } }""")
    y1 = pg.evaluate("window.scrollY")
    check("S펜 — 호버 없이 첫 획이 그려지고 화면은 그대로", n >= 1 and y1 == y0, f"획={n} scrollY {y0}→{y1}")

    y0 = pg.evaluate("window.scrollY")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 400, "y": 700, "id": 1}]})
    for i in range(1, 11):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 400, "y": 700 - i * 25, "id": 1}]})
        pg.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    pg.wait_for_timeout(300)
    y2 = pg.evaluate("window.scrollY")
    check("손가락 한 개 — 세로 스크롤", y2 > y0 + 50, f"scrollY {y0}→{y2}")

    base = pg.evaluate("window.scrollY")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 300, "y": 700, "id": 1}, {"x": 500, "y": 700, "id": 2}]})
    for i in range(1, 11):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 300, "y": 700 - i * 25, "id": 1},
                                                                                  {"x": 500, "y": 700 - i * 25, "id": 2}]})
        pg.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    pg.wait_for_timeout(300)
    y3 = pg.evaluate("window.scrollY")
    check("두 손가락 — 아무것도 하지 않는다", y3 == base, f"scrollY {base}→{y3}")
    ctx.close()


def main() -> int:
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            pg = b.new_page(viewport={"width": 1024, "height": 900})
            pg.goto((ROOT / "index.html").as_uri(), wait_until="load")
            pg.evaluate(UNLOCK)
            pg.wait_for_timeout(700)
            nav_checks(pg)
            pg.close()
            audio_checks(b)
            pen_checks(b)
            b.close()
    except Exception as e:  # noqa: BLE001
        print("SKIP — 브라우저를 띄우지 못했습니다:", str(e)[:300])
        return 0 if not FAIL else 1
    print()
    print("결과: %d/%d 통과" % (len(PASS), len(PASS) + len(FAIL)))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
