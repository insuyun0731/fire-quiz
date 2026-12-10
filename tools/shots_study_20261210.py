#!/usr/bin/env python3
"""study.html 폭별 실화면 캡처 + 넘침 계측 (2026-12-10 경량화·태블릿 점검).

    LD_LIBRARY_PATH=/workspace/.libs python3 tools/shots_study_20261210.py [--round 2026-12-08]
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/tmp-1210-lazy/shots"
PORT = 8794

VIEWPORTS = [
    ("400", 400, 900, "light"),
    ("400", 400, 900, "dark"),
    ("900", 900, 1400, "light"),
    ("900", 900, 1400, "dark"),
    ("1480", 1480, 925, "light"),
    ("1480", 1480, 925, "dark"),
    ("1120", 1120, 800, "light"),
]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def main(argv):
    rnd = "2026-12-09"
    if "--round" in argv:
        rnd = argv[argv.index("--round") + 1]
    from playwright.sync_api import sync_playwright

    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    errors = []
    summary = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, w, h, theme in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
                "localStorage.setItem('fx_theme','" + theme + "');}catch(e){}"
            )
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(f"{name}/{theme}: {e}"))
            pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=45000)
            pg.wait_for_timeout(2000)
            if rnd != "2026-12-09":
                pg.evaluate("(r) => setRound(r)", rnd)
                pg.wait_for_timeout(1600)
            tag = f"{name}-{theme}"
            pg.screenshot(path=f"{OUT}/{tag}-top.png")
            # 수치 비교표 · 계산 카드 · 숫자 짝 · 시뮬레이터가 있는 지점까지
            pg.evaluate("""() => {
              const p = document.querySelector('.round-panel:not([hidden])');
              const w = p.querySelector('.fx5-pairs') || p.querySelector('.ch-sec');
              if (w) w.scrollIntoView({block: 'start'});
            }""")
            pg.wait_for_timeout(400)
            pg.screenshot(path=f"{OUT}/{tag}-pairs.png")
            pg.evaluate("""() => {
              const p = document.querySelector('.round-panel:not([hidden])');
              const c = p.querySelector('.fx5-calc');
              if (c) c.scrollIntoView({block: 'center'});
            }""")
            pg.wait_for_timeout(400)
            pg.screenshot(path=f"{OUT}/{tag}-calc.png")
            pg.evaluate("""() => {
              const p = document.querySelector('.round-panel:not([hidden])');
              const t = p.querySelector('.tbl-scroll') || p.querySelector('table');
              if (t) t.scrollIntoView({block: 'center'});
            }""")
            pg.wait_for_timeout(300)
            pg.screenshot(path=f"{OUT}/{tag}-table.png")

            m = pg.evaluate("""() => {
              const r = (el) => el ? Math.round(el.getBoundingClientRect().width) : 0;
              const p = document.querySelector('.round-panel:not([hidden])');
              const card = p ? p.querySelector('.card') : null;
              const cardBox = card ? card.getBoundingClientRect() : null;
              const over = [...document.querySelectorAll('.round-panel:not([hidden]) *')]
                .filter(el => el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX === 'visible')
                .slice(0, 6).map(el => (el.className || el.tagName) + ':' + el.scrollWidth + '>' + el.clientWidth);
              return {
                vw: innerWidth,
                docScroll: document.documentElement.scrollWidth,
                bodyScroll: document.body.scrollWidth,
                topbar: r(document.querySelector('.topbar-inner')),
                container: r(document.querySelector('main.container')),
                card: r(card),
                cardLeft: cardBox ? Math.round(cardBox.left) : null,
                cardRight: cardBox ? Math.round(innerWidth - cardBox.right) : null,
                calc: r(p && p.querySelector('.fx5-calc')),
                pairs: r(p && p.querySelector('.fx5-pairs')),
                sim: r(p && p.querySelector('.pw-sim, .spr-sim, .gas-sim, .mist-sim, .foam-sim')),
                overflow: over
              };
            }""")
            summary.append({"vp": tag, **m})
            ctx.close()
        browser.close()
    httpd.shutdown()
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if errors:
        print("\n페이지 예외:")
        for e in errors:
            print("  ", e)
    print(f"\n저장: {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
