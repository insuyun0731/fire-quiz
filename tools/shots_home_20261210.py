#!/usr/bin/env python3
"""home.html 폭별 실화면 캡처 + 첫 화면 계측 (2026-12-10 리디자인 검수).

    LD_LIBRARY_PATH=/workspace/.libs python3 tools/shots_home_20261210.py
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/tmp-home-1210"
PORT = 8802

VIEWPORTS = [
    ("390", 390, 844, "light"),
    ("390", 390, 844, "dark"),
    ("900", 900, 1400, "light"),
    ("900", 900, 1400, "dark"),
]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def main():
    from playwright.sync_api import sync_playwright

    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    errors = []
    summary = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, w, h, theme in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
                "localStorage.setItem('fx_theme','" + theme + "');}catch(e){}"
            )
            pg = ctx.new_page()
            msgs = []
            pg.on("pageerror", lambda e: msgs.append("pageerror: " + str(e)))
            pg.on("console", lambda m: msgs.append("console." + m.type + ": " + m.text) if m.type in ("error",) else None)
            pg.goto(f"http://127.0.0.1:{PORT}/home.html", wait_until="load", timeout=45000)
            pg.wait_for_timeout(2600)
            try:
                pg.evaluate("() => { document.querySelectorAll('#fxUpdBanner,[id*=Toast],[class*=toast]').forEach(e => { e.style.display = 'none'; }); }")
            except Exception:
                pass
            tag = f"{name}-{theme}"
            pg.screenshot(path=f"{OUT}/{tag}-fold.png")
            pg.screenshot(path=f"{OUT}/{tag}-full.png", full_page=True)

            m = pg.evaluate("""() => {
              const r = (el) => el ? Math.round(el.getBoundingClientRect().width) : 0;
              const top = (sel) => { const el = document.querySelector(sel); if (!el) return null;
                const b = el.getBoundingClientRect(); return Math.round(b.top); };
              const over = [...document.querySelectorAll('body *')]
                .filter(el => el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX === 'visible')
                .slice(0, 8).map(el => (el.className || el.tagName) + ':' + el.scrollWidth + '>' + el.clientWidth);
              return {
                vw: innerWidth, docScroll: document.documentElement.scrollWidth,
                heroW: r(document.querySelector('.hm-hero')),
                ddayTop: top('.hm-dday'), tilesTop: top('.hm-tiles'),
                routineTop: top('#hmRoutine'), routineBottom: (() => { const e=document.querySelector('#hmRoutine'); if(!e) return null; return Math.round(e.getBoundingClientRect().bottom); })(),
                tileCols: getComputedStyle(document.querySelector('.hm-tiles')).gridTemplateColumns,
                syncDot: (() => { const e = document.getElementById('hmChipSync'); if (!e) return null;
                  const cs = getComputedStyle(e); return { w: cs.width, h: cs.height, bg: cs.backgroundColor }; })(),
                folds: [...document.querySelectorAll('details.hm-fold')].map(d => d.open),
                overflow: over
              };
            }""")
            summary.append({"vp": tag, **m})
            if msgs:
                errors.append((tag, msgs[:6]))
            ctx.close()
        browser.close()
    httpd.shutdown()
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if errors:
        print("\n콘솔/페이지 오류:")
        for tag, ms in errors:
            print(" ", tag, ms)
    print(f"\n저장: {OUT}")


if __name__ == "__main__":
    main()
