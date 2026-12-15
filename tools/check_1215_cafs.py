#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-15 10:30 재검수(P0 1건·P1 1건) 반영 — study.html 실렌더 검증.

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/check_1215_cafs.py

- P0: ⑤ 압축공기포 컴프레서 OFF(공기 0)에서 방출구·낙하 입자·트레이가 액상 포수용액이 되고
      트레이 팽창포 거품이 0개. 같은 입력에서 ON → OFF → ON 으로 거품 9 → 0 → 9 재현.
      다른 네 방식(②③④·① 라인)의 방출부 거품은 그대로인지 회귀.
- P1: 낭독·화면 해설이 공기 0에서 팽창포를 먼저 말하지 않고 현재 상태만 설명.
- 400·1480 px × 라이트·다크 가로 넘침 0, pageerror 0, 소리 OFF AudioContext 0회,
      낭독 조건 변경에 speechSynthesis.cancel() 0회.
"""
from __future__ import annotations

import functools
import http.server
import os
import pathlib
import socketserver
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
DL = pathlib.Path("/workspace/downloads")
PORT = 8093
BASE = f"http://127.0.0.1:{PORT}/study.html"
PASS, FAIL = [], []

TOKEN = ('{"v":1,"h":"b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",'
         '"exp":%d}') % (int(time.time() * 1000) + 86400000 * 30)

# 캔버스 계측 — #foam1 캔버스의 프레임 수와 트레이 영역 arc(거품) 좌표를 센다.
INIT = """
try{ localStorage.setItem('fxAuth.v1', JSON.stringify(%s)); localStorage.setItem('fx_theme','light'); }catch(e){}
window.__ac = 0; window.__cancel = 0; window.__speak = [];
window.__arcs = []; window.__fr = 0;
(function(){
  try{
    var AC = window.AudioContext || window.webkitAudioContext;
    if (AC) { var W = function(){ window.__ac++; return new AC(arguments[0]); }; window.AudioContext = W; window.webkitAudioContext = W; }
    if (window.speechSynthesis) {
      window.speechSynthesis.speak = function(u){ window.__speak.push((u&&u.text)||''); };
      window.speechSynthesis.cancel = function(){ window.__cancel++; };
    }
  }catch(e){}
  var P = CanvasRenderingContext2D.prototype;
  var _cv = P.clearRect;
  P.clearRect = function(){
    try { if (this.canvas && this.canvas.closest('#foam1')) window.__fr++; } catch(e){}
    return _cv.apply(this, arguments);
  };
  var _arc = P.arc;
  P.arc = function(x,y,r){
    try {
      if (this.canvas && this.canvas.closest('#foam1') && x >= 602 && x <= 700 && y >= 430 && y <= 514) {
        window.__arcs.push([x, y, r]);
      }
    } catch(e){}
    return _arc.apply(this, arguments);
  };
})();
""" % TOKEN

TAB = "(n) => { const b = document.querySelector('#foam1 .pw-sysb[data-sys=\"' + n + '\"]'); if (b) { b.click(); return true; } return false; }"
SCEN = "(i) => { const b = document.querySelectorAll('#f1Scen .pw-scen-btn')[i]; if (b) { b.click(); return true; } return false; }"
TXT = "(sel) => { const e = document.querySelector(sel); return e ? e.textContent : ''; }"
TILES = """() => Array.from(document.querySelectorAll('#foam1 .pw-tile')).map(t => ({
  label: (t.querySelector('i')||{}).textContent || '',
  value: (t.querySelector('b span')||{}).textContent || ''
}))"""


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


def txt(pg, sel):
    return pg.evaluate(TXT, sel).strip()


def tmap(pg):
    return {(t["label"] or "").strip(): (t["value"] or "").strip() for t in pg.evaluate(TILES)}


def tray(pg, ms=420):
    """트레이 영역의 프레임당 거품 arc 수 = (arc 수) / (프레임 수 × 2: 몸통 + 하이라이트)."""
    pg.evaluate("() => { window.__arcs = []; window.__fr = 0; }")
    pg.wait_for_timeout(ms)
    n = pg.evaluate("() => window.__arcs.length")
    fr = pg.evaluate("() => window.__fr")
    return round(n / (max(1, fr) * 2), 2), n, fr


def render(pg, tag):
    over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    check(f"[{tag}] 가로 넘침 0", over <= 1, over)
    ids = pg.evaluate("() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) .ch-sec')).map(e=>e.id).filter(Boolean)")
    check(f"[{tag}] 12-15 패널 절 s191~s196", all(s in ids for s in ["s191", "s192", "s193", "s194", "s195", "s196"]), ids)
    cnt = pg.evaluate("""() => {const p=document.querySelector('.round-panel[data-round-id="2026-12-15"]');
      return {tbl:p.querySelectorAll('table').length, fig:p.querySelectorAll('figure.fig').length,
              sim:p.querySelectorAll('.pw-sim').length};}""")
    check(f"[{tag}] 표 12 · 도해 5 · 시뮬레이터 2", cnt["tbl"] == 12 and cnt["fig"] == 5 and cnt["sim"] == 2, cnt)
    bad = pg.evaluate("""() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) *')).filter(e=>{
      if(e.scrollWidth<=e.clientWidth+2) return false;
      if(e.closest('.tbl-scroll')) return false;
      if(['INPUT','SELECT','CANVAS','SVG'].includes(e.tagName)) return false;
      if(e.classList.contains('fx-clause')) return false;
      const cs=getComputedStyle(e);
      if(cs.textOverflow==='ellipsis' && cs.overflow!=='visible') return false;
      return true;}).length""")
    check(f"[{tag}] 표 밖 가로 넘침 요소 0", bad == 0, bad)
    body = pg.inner_text("body")
    check(f"[{tag}] '공기 주입 없음 — 포 아님' 잔존 0", "포 아님" not in body, body.count("포 아님"))


def cafs(pg, tag):
    pg.evaluate("() => {const s=document.getElementById('foam1'); if(s) s.scrollIntoView({block:'center'});}")
    pg.wait_for_timeout(350)
    pg.evaluate(TAB, 4)          # ⑤ 압축공기포
    pg.wait_for_timeout(600)
    pg.evaluate(SCEN, 0)         # 정상 · 습포(공기비 8:1, 컴프레서 ON)
    pg.wait_for_timeout(500)

    # ── ON ──
    m = tmap(pg)
    check(f"[{tag}] ⑤ ON — 포수용액 300·물 291·원액 9.00",
          m.get("포수용액 유량") == "300" and m.get("물 유량(모형)") == "291" and m.get("원액 유량(모형)") == "9.00", m)
    b_on, n_on, fr_on = tray(pg)
    check(f"[{tag}] ⑤ ON — 트레이 팽창포 9개", abs(b_on - 9) < 0.01, (b_on, n_on, fr_on))
    narr_on = txt(pg, "#f1Narr")
    check(f"[{tag}] ⑤ ON — 낭독이 공기 주입·팽창포를 설명", "주입해 공기비 8" in narr_on and "팽창포가 떨어져" in narr_on, narr_on[:110])
    w2_on = txt(pg, "#f1W2")
    check(f"[{tag}] ⑤ ON — 해설이 믹싱챔버 포를 설명", "미세한 포가 됩니다" in w2_on, w2_on[:90])

    # ── OFF (컴프레서 정지) ──
    pg.evaluate(SCEN, 2)
    pg.wait_for_timeout(500)
    m = tmap(pg)
    check(f"[{tag}] ⑤ OFF — 원액 9.00 유지·공기 0",
          m.get("원액 유량(모형)") == "9.00" and m.get("공기 유량(상압 환산)") == "0", m)
    b_off, n_off, fr_off = tray(pg)
    check(f"[{tag}] ⑤ OFF — 트레이 팽창포 0개", b_off == 0, (b_off, n_off, fr_off))
    narr_off = txt(pg, "#f1Narr")
    check(f"[{tag}] ⑤ OFF — 낭독이 현재 상태만 (물 291·원액 9.00·주입하지 않)",
          "주입하지 않" in narr_off and "물 291" in narr_off and "원액 9.00" in narr_off, narr_off[:140])
    check(f"[{tag}] ⑤ OFF — 낭독에 '주입해 공기비' 선행 문장 없음", "주입해 공기비" not in narr_off, narr_off[:90])
    check(f"[{tag}] ⑤ OFF — 낭독에 팽창비 약 N 대 1 없음", "팽창비 약" not in narr_off, narr_off[:90])
    w2_off = txt(pg, "#f1W2")
    check(f"[{tag}] ⑤ OFF — 해설도 '미세한 포' 없이 액상", "미세한 포가" not in w2_off and "액상 포수용액" in w2_off, w2_off[:110])

    # ── OFF → ON 복귀 ──
    pg.evaluate(SCEN, 0)
    pg.wait_for_timeout(500)
    b_back, n_back, fr_back = tray(pg)
    check(f"[{tag}] ⑤ OFF→ON — 트레이 팽창포 9개 복귀", abs(b_back - 9) < 0.01, (b_back, n_back, fr_back))
    narr_back = txt(pg, "#f1Narr")
    check(f"[{tag}] ⑤ OFF→ON — 낭독 팽창포 설명 복귀", "주입해 공기비 8" in narr_back, narr_back[:90])

    # ── 다른 네 방식 회귀 ──
    for n, name in ((1, "② 펌프"), (2, "③ 프레셔"), (3, "④ 프레셔사이드")):
        pg.evaluate(TAB, n)
        pg.wait_for_timeout(450)
        b, cnt, fr = tray(pg)
        check(f"[{tag}] {name} — 방출부 거품 9개 유지", abs(b - 9) < 0.01, (b, cnt, fr))
    pg.evaluate(TAB, 0)          # ① 라인(별도 drawDischarge)
    pg.wait_for_timeout(400)
    pg.evaluate(TAB, 4)
    pg.wait_for_timeout(300)


def sound_tts(pg, tag):
    ac0 = pg.evaluate("() => window.__ac")
    if pg.evaluate("() => document.getElementById('f1Sfx').getAttribute('aria-pressed')") != "false":
        pg.click("#f1Sfx")
        pg.wait_for_timeout(150)
    pg.evaluate(TAB, 4)
    pg.wait_for_timeout(200)
    pg.click("#f1Play")
    pg.wait_for_timeout(400)
    pg.evaluate(SCEN, 2)
    pg.wait_for_timeout(250)
    pg.evaluate(SCEN, 0)
    pg.wait_for_timeout(250)
    pg.evaluate(TAB, 0)
    pg.wait_for_timeout(200)
    pg.click("#f1Reset")
    pg.wait_for_timeout(300)
    ac1 = pg.evaluate("() => window.__ac")
    check(f"[{tag}] 소리 OFF — AudioContext 0회", ac1 - ac0 == 0, (ac0, ac1))
    pg.click("#f1NarrBtn")
    pg.wait_for_timeout(300)
    sp = pg.evaluate("() => window.__speak.length")
    c0 = pg.evaluate("() => window.__cancel")
    for i, v in ((1, 30), (1, 20), (0, 420)):
        pg.evaluate("""(a) => { const ins = document.querySelectorAll('#f1Sliders input[type=range]');
          const el = ins[a.i]; if (!el) return null; el.value = a.v;
          el.dispatchEvent(new Event('input', {bubbles:true})); return el.value; }""", {"i": i, "v": v})
        pg.wait_for_timeout(220)
    c1 = pg.evaluate("() => window.__cancel")
    check(f"[{tag}] 낭독 발화 있음 · 조건 변경 cancel() 0", sp > 0 and c1 == c0, (sp, c0, c1))
    pg.click("#f1NarrBtn")
    pg.wait_for_timeout(200)


def modal(pg, tag):
    btn = pg.locator('.round-panel[data-round-id="2026-12-15"] [data-inspection-mount] [data-inspection-btn]').first
    btn.scroll_into_view_if_needed()
    btn.click(timeout=8000)
    pg.wait_for_timeout(600)
    body = pg.inner_text("body")
    check(f"[{tag}] 검수표 열림 · 이번 2건 반영", "압축공기포 방출 그림" in body and "압축공기포 낭독 분기" in body, "")
    check(f"[{tag}] 검수표 갱신 시각 2026-12-15 11:05", "2026-12-15 11:05" in body, "")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def main():
    from playwright.sync_api import sync_playwright
    srv = serve()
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
                    if theme == "light":
                        cafs(pg, tag)
                    if w == 400 and theme == "light":
                        sound_tts(pg, tag)
                        modal(pg, tag)
                    ctx.close()

            # ── 대표 캡처: ⑤ ON / OFF ──
            for theme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
                ctx.add_init_script(INIT.replace("'light'", "'%s'" % theme))
                pg = ctx.new_page()
                pg.goto(BASE, wait_until="domcontentloaded", timeout=60000)
                pg.wait_for_timeout(2500)
                pg.evaluate("() => {const b=document.getElementById('fxUpdBanner'); if(b) b.remove();}")
                pg.evaluate("() => {const s=document.getElementById('foam1'); s.scrollIntoView({block:'center'});}")
                pg.evaluate(TAB, 4)
                pg.click("#f1Play")
                pg.evaluate(SCEN, 0)
                pg.wait_for_timeout(900)
                pg.locator("#foam1").screenshot(path=str(DL / f"study-1215-cafs-on-{theme}-400.png"))
                pg.evaluate(SCEN, 2)
                pg.wait_for_timeout(900)
                pg.locator("#foam1").screenshot(path=str(DL / f"study-1215-cafs-off-{theme}-400.png"))
                pg.click("#f1Play")
                ctx.close()
            print("  · 캡처:", DL / "study-1215-cafs-on-light-400.png", "외 3장")
        finally:
            b.close()
            srv.shutdown()
    print("\n결과:", "PASS" if not FAIL else f"FAIL {len(FAIL)}건")
    for f in FAIL:
        print("  -", f)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    for cand in ("/workspace/.local/chromeflat",
                 "/workspace/.libs"):
        if os.path.isdir(cand):
            os.environ["LD_LIBRARY_PATH"] = cand + ":" + os.environ.get("LD_LIBRARY_PATH", "")
            break
    sys.exit(main())
