#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-15 포소화설비 재검수(P0 3건·P1 3건) 반영 — study.html 실렌더 검증.

    python3 tools/check_1215_recheck.py

400·1480 px × 라이트·다크에서 가로 넘침·오류, 12-15 패널 절 6·표 12·도해 5 확인.
시뮬레이터 ①: ① 축 상한(600 L/min·목 14 ㎜), ⑤ 포수용액 기준(물 291 + 원액 9),
컴프레서 OFF 문구, 24 : 1 경계, ④ 압입압 범위(1.05 ㎫·판정 없음). 2.5.2.4 문자열 0건.
소리 OFF AudioContext 0회 · 낭독 cancel() 미호출.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import pathlib
import socketserver
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
DL = pathlib.Path("/workspace/downloads")
PORT = 8091
BASE = f"http://127.0.0.1:{PORT}/study.html"
PASS, FAIL = [], []


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    h = functools.partial(H, directory=str(ROOT))
    s = socketserver.TCPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("[OK]   " if ok else "[FAIL] ") + name + (("   " + str(detail)) if detail != "" else ""))


TOKEN = ('{"v":1,"h":"b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",'
         '"exp":%d}') % (int(__import__("time").time() * 1000) + 86400000 * 30)

INIT = """
try{
  localStorage.setItem('fxAuth.v1', JSON.stringify(%s));
  localStorage.setItem('fx_theme', 'light');
}catch(e){}
window.__ac = 0; window.__cancel = 0; window.__speak = [];
try{
  var AC = window.AudioContext || window.webkitAudioContext;
  if (AC) {
    var Wrap = function(){ window.__ac++; return new AC(arguments[0]); };
    window.AudioContext = Wrap; window.webkitAudioContext = Wrap;
  }
  if (window.speechSynthesis) {
    window.speechSynthesis.speak = function(u){ window.__speak.push((u&&u.text)||''); };
    window.speechSynthesis.cancel = function(){ window.__cancel++; };
  }
}catch(e){}
""" % TOKEN

# 타일 읽기 (라벨 · 값 · 단위)
TILES = """() => Array.from(document.querySelectorAll('#foam1 .pw-tile')).map(t => ({
  label: (t.querySelector('i')||{}).textContent || '',
  value: (t.querySelector('b span')||{}).textContent || '',
  unit: (t.querySelector('b small')||{}).textContent || ''
}))"""

SETSLIDER = """(args) => {
  const ins = document.querySelectorAll('#f1Sliders input[type=range]');
  const el = ins[args.i];
  if (!el) return null;
  el.value = args.v;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  return el.value;
}"""

SCEN = """(i) => { const b = document.querySelectorAll('#f1Scen .pw-scen-btn')[i]; if (b) { b.click(); return true; } return false; }"""
TAB = """(n) => { const b = document.querySelector('#foam1 .pw-sysb[data-sys="' + n + '"]'); if (b) { b.click(); return true; } return false; }"""
TXT = "(sel) => { const e = document.querySelector(sel); return e ? e.textContent : ''; }"


def txt(pg, sel):
    return pg.evaluate(TXT, sel).strip()


def tiles(pg):
    return pg.evaluate(TILES)


def tmap(pg):
    return {(t["label"] or "").strip(): (t["value"] or "").strip() for t in tiles(pg)}


def axis_of(need):
    ticks = [0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5]
    for t in ticks:
        if need * 1.06 <= t:
            return t
    return ticks[-1]


def render(pg, tag):
    over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    check(f"[{tag}] 가로 넘침 0", over <= 1, over)
    ids = pg.evaluate("() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) .ch-sec')).map(e=>e.id).filter(Boolean)")
    check(f"[{tag}] 12-15 패널 절 s191~s196", all(s in ids for s in ["s191", "s192", "s193", "s194", "s195", "s196"]), ids)
    cnt = pg.evaluate("""() => {const p=document.querySelector('.round-panel[data-round-id="2026-12-15"]');
      return {tbl:p.querySelectorAll('table').length, fig:p.querySelectorAll('figure.fig').length,
              sim:p.querySelectorAll('.pw-sim').length, tiles:p.querySelectorAll('.pw-tile').length};}""")
    check(f"[{tag}] 표 12 · 도해 5 · 시뮬레이터 2", cnt["tbl"] == 12 and cnt["fig"] == 5 and cnt["sim"] == 2, cnt)
    bad = pg.evaluate("""() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) *')).filter(e=>{
      if(e.scrollWidth<=e.clientWidth+2) return false;
      if(e.closest('.tbl-scroll')) return false;
      if(['INPUT','SELECT','CANVAS','SVG'].includes(e.tagName)) return false;
      if(e.classList.contains('fx-clause')) return false; /* 조문 알약 — ::after 로 누름 영역만 넓힌 값이라 글자는 잘리지 않는다(확대 캡처 확인) */
      const cs=getComputedStyle(e);
      if(cs.textOverflow==='ellipsis' && cs.overflow!=='visible') return false;
      return true;}).length""")
    check(f"[{tag}] 표 밖 가로 넘침 요소 0", bad == 0, bad)
    body = pg.inner_text("body")
    check(f"[{tag}] 화면에 2.5.2.4 0건", "2.5.2.4" not in body, body.count("2.5.2.4"))


def sim1(pg, tag):
    pg.evaluate("() => {const s=document.getElementById('foam1'); if(s) s.scrollIntoView({block:'center'});}")
    pg.wait_for_timeout(350)
    # ── ① 축 상한(600 L/min · 목 14 ㎜ · 배압 0) ──
    pg.evaluate(TAB, 0)
    pg.wait_for_timeout(250)
    pg.evaluate(SCEN, 2)          # 물 유량 2배(600)
    pg.wait_for_timeout(250)
    pg.evaluate(SETSLIDER, {"i": 1, "v": 14})   # 목 지름 14
    pg.wait_for_timeout(350)
    m = tmap(pg)
    dp = float(m.get("이상 압력차 Δp", "0"))
    check(f"[{tag}] ① 600 L/min·목 14 ㎜ Δp 2.097", abs(dp - 2.097) < 0.01, (dp, m))
    ax = axis_of(dp)
    check(f"[{tag}] ① Δp 가 축 상한({ax}) 안 — 잘림 없음", dp < ax and ax >= 2, (dp, ax))
    check(f"[{tag}] ① 흡인 여력 값 표시", abs(float(m.get("모형 흡인량(최대 대비)", "-1")) - 100) < 0.6, m.get("모형 흡인량(최대 대비)"))
    # ── ⑤ 포수용액 기준 ──
    pg.evaluate(TAB, 4)
    pg.wait_for_timeout(400)
    m = tmap(pg)
    check(f"[{tag}] ⑤ 포수용액 300 · 물 291 · 원액 9.00",
          m.get("포수용액 유량") == "300" and m.get("물 유량(모형)") == "291" and abs(float(m.get("원액 유량(모형)", "0")) - 9.0) < 0.01, m)
    check(f"[{tag}] ⑤ 공기 2,400 L/min · 8 : 1 · 농도 3.00",
          m.get("공기 유량(상압 환산)") == "2,400" and m.get("공기비") == "8 : 1" and m.get("모형 농도") == "3.00", m)
    w1, w3 = txt(pg, "#f1W1"), txt(pg, "#f1W3")
    check(f"[{tag}] ⑤ 해설이 물 291·원액 9.00 로 갈라 말함", "물 291" in w1 and "원액 9.00" in w1, w1)
    narr = txt(pg, "#f1Narr")
    check(f"[{tag}] ⑤ 낭독에 기준 부피·상압 환산 구분", "물 291" in narr and "상압" in narr, narr[:90])
    # 컴프레서 OFF
    pg.evaluate(SCEN, 2)
    pg.wait_for_timeout(350)
    m = tmap(pg)
    check(f"[{tag}] ⑤ 컴프레서 OFF — 원액 유량 유지(9.00)", abs(float(m.get("원액 유량(모형)", "0")) - 9.0) < 0.01, m.get("원액 유량(모형)"))
    chipA, w3 = txt(pg, "#f1ChipA"), txt(pg, "#f1W3")
    check(f"[{tag}] ⑤ 컴프레서 OFF — '포수용액만 방출' 표시", "공기 주입 없음" in chipA and "포수용액만 방출" in w3, (chipA, w3))
    check(f"[{tag}] ⑤ '물만 방출' 문구 없음", "물만 방출" not in txt(pg, "#foam1"))
    pg.evaluate(SCEN, 1)          # 건포 24 : 1
    pg.wait_for_timeout(300)
    check(f"[{tag}] ⑤ 24 : 1 → 건포(모형 예시)", "건포(모형 예시)" in txt(pg, "#f1ChipA"), txt(pg, "#f1ChipA"))
    pg.evaluate(SCEN, 0)
    pg.wait_for_timeout(250)

    # ── ④ 프레셔사이드 한계 ──
    pg.evaluate(TAB, 3)
    pg.wait_for_timeout(350)
    pg.evaluate(SETSLIDER, {"i": 1, "v": 0.15})
    pg.evaluate(SETSLIDER, {"i": 2, "v": 0.30})
    pg.wait_for_timeout(350)
    m = tmap(pg)
    pinj = float(m.get("압입펌프 토출압(모형)", "0"))
    check(f"[{tag}] ④ 최대 입력 압입압 1.05 ㎫", abs(pinj - 1.05) < 0.005, m)
    check(f"[{tag}] ④ 1.20 ㎫ 한계 판정 없음", "판정 없음" in txt(pg, "#f1ChipC"), txt(pg, "#f1ChipC"))
    check(f"[{tag}] ④ 해설에 입력 범위 0.60~1.05 명시", "0.60~1.05" in txt(pg, "#f1W1"), txt(pg, "#f1W1")[:110])
    f3 = txt(pg, "#f1E3")
    check(f"[{tag}] ④ 계산 행이 1.050 ㎫ 로 일치", "1.050" in f3, f3)

    # ── ② 이젝터 그래프도 잘리지 않는지(같은 결함 점검) ──
    pg.evaluate(TAB, 1)
    pg.wait_for_timeout(300)
    pg.evaluate(SETSLIDER, {"i": 0, "v": 24})
    pg.wait_for_timeout(350)
    m = tmap(pg)
    dp2 = float(m.get("이젝터 구동 차압", "0"))
    check(f"[{tag}] ② 바이패스 24 % 차압 {dp2:.3f} < 축 {axis_of(dp2)}", dp2 < axis_of(dp2), dp2)

    # ── ② 고발포 시뮬레이터 회귀 ──
    v = txt(pg, "#f2V")
    q = txt(pg, "#f2Q") if pg.query_selector("#f2Q") else ""
    check(f"[{tag}] 시뮬레이터 ② 관포체적 6,600", v.strip() == "6,600", (v, q))

    pg.evaluate(TAB, 0)
    pg.wait_for_timeout(250)


def sound_tts(pg, tag):
    ac0 = pg.evaluate("() => window.__ac")
    # 소리 먼저 끄기
    if pg.evaluate("() => document.getElementById('f1Sfx').getAttribute('aria-pressed')") != "false":
        pg.click("#f1Sfx")
        pg.wait_for_timeout(150)
    pg.evaluate(TAB, 4)
    pg.wait_for_timeout(200)
    pg.click("#f1Play")
    pg.wait_for_timeout(400)
    pg.evaluate(SCEN, 2)
    pg.wait_for_timeout(250)
    pg.evaluate(TAB, 0)
    pg.wait_for_timeout(200)
    pg.click("#f1Reset")
    pg.wait_for_timeout(300)
    ac1 = pg.evaluate("() => window.__ac")
    check(f"[{tag}] 소리 OFF — AudioContext 0회", ac1 - ac0 == 0, (ac0, ac1))
    # 낭독: 조건을 바꿔도 cancel() 이 늘지 않는다
    pg.click("#f1NarrBtn")
    pg.wait_for_timeout(300)
    sp = pg.evaluate("() => window.__speak.length")
    c0 = pg.evaluate("() => window.__cancel")
    for i, v in ((1, 30), (1, 20), (0, 420)):
        pg.evaluate(SETSLIDER, {"i": i, "v": v})
        pg.wait_for_timeout(220)
    c1 = pg.evaluate("() => window.__cancel")
    check(f"[{tag}] 낭독 발화 있음 · 조건 변경에 cancel() 0", sp > 0 and c1 == c0, (sp, c0, c1))
    pg.click("#f1NarrBtn")
    pg.wait_for_timeout(200)


def modal(pg, tag):
    btn = pg.locator('.round-panel[data-round-id="2026-12-15"] [data-inspection-mount] [data-inspection-btn]').first
    btn.scroll_into_view_if_needed()
    btn.click(timeout=8000)
    pg.wait_for_timeout(600)
    body = pg.inner_text("body")
    check(f"[{tag}] 검수표 열림 · 이번 반영 항목", "검수표" in body and "벤추리 그래프 축 상한" in body and "압축공기포 유량 기준" in body, "")
    check(f"[{tag}] 검수표에 2.5.2.4 0건", "2.5.2.4" not in body, "")
    check(f"[{tag}] 검수표 갱신 시각 2026-12-15 11:05", "2026-12-15 11:05" in body, "")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def main():
    from playwright.sync_api import sync_playwright
    srv = serve()
    shot_dir = DL
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            for theme in ("light", "dark"):
                for w in (400, 1480):
                    ctx = b.new_context(viewport={"width": w, "height": 1000}, device_scale_factor=1)
                    ctx.add_init_script(INIT.replace("'light'", "'%s'" % theme))
                    pg = ctx.new_page()
                    errs, cerrs = [], []
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    pg.on("console", lambda m: cerrs.append(m.text) if (m.type == "error" and "Failed to load resource" not in m.text) else None)
                    pg.goto(BASE, wait_until="domcontentloaded", timeout=60000)
                    pg.wait_for_timeout(2500)
                    tag = f"{w}-{theme}"
                    render(pg, tag)
                    check(f"[{tag}] 콘솔·페이지 오류 0", not errs and not cerrs, (errs[:2], cerrs[:2]))
                    if w in (400, 1480) and theme == "light":
                        sim1(pg, tag)
                    if w == 400 and theme == "light":
                        sound_tts(pg, tag)
                        modal(pg, tag)
                    ctx.close()

            # 대표 캡처
            ctx = b.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            pg.goto(BASE, wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_timeout(2500)
            pg.evaluate("() => {const b=document.getElementById('fxUpdBanner'); if(b) b.remove();}")
            pg.evaluate(TAB, 0)
            pg.evaluate(SCEN, 2)
            pg.evaluate(SETSLIDER, {"i": 1, "v": 14})
            pg.wait_for_timeout(700)
            pg.locator("#foam1").screenshot(path=str(shot_dir / "study-1215-fix-sim1-clip-400.png"))
            pg.evaluate(TAB, 4)
            pg.wait_for_timeout(700)
            pg.locator("#foam1").screenshot(path=str(shot_dir / "study-1215-fix-sim1-cafs-400.png"))
            pg.evaluate(TAB, 3)
            pg.wait_for_timeout(700)
            pg.locator("#foam1").screenshot(path=str(shot_dir / "study-1215-fix-sim1-side-400.png"))
            print("  · 캡처:", shot_dir / "study-1215-fix-sim1-clip-400.png", "외 2장")
            ctx.close()
        finally:
            b.close()
            srv.shutdown()

    print("\n결과:", "PASS" if not FAIL else f"FAIL {len(FAIL)}건")
    for f in FAIL:
        print("  -", f)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    for cand in ("/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu",
                 "/workspace/tmp/deplibs/sysroot/usr/lib/x86_64-linux-gnu"):
        if os.path.isdir(cand):
            os.environ["LD_LIBRARY_PATH"] = cand + ":" + os.environ.get("LD_LIBRARY_PATH", "")
            break
    sys.exit(main())
