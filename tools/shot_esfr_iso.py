#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ESFR 시뮬레이터 검증 캡처 — 400/1120px, 라이트·다크, 넘침·콘솔 오류.

    python3 tools/shot_esfr_iso.py 1120 light [out.png]
"""
import os, sys, json, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8831
AUTH = ('try{localStorage.setItem("fxAuth.v1",JSON.stringify({v:1,h:"'
        'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"'
        ',exp:Date.now()+86400000}));localStorage.setItem("fire_study_round_v1","2026-12-14");'
        'localStorage.setItem("fx_theme","%s");}catch(e){}')


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    from playwright.sync_api import sync_playwright
    h = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    time.sleep(0.3)
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 1120
    theme = sys.argv[2] if len(sys.argv) > 2 else "light"
    tag = sys.argv[3] if len(sys.argv) > 3 else "esfr"
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": w, "height": 1000}, device_scale_factor=2,
                          is_mobile=w < 600, has_touch=w < 600)
        c.add_init_script(AUTH % theme)
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.on("console", lambda m: errs.append("console:" + m.text[:200]) if m.type == "error" else None)
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=90000)
        pg.wait_for_timeout(2500)
        pg.evaluate("() => document.querySelectorAll('.pagenav,.topbar').forEach(e=>e.remove())")
        over = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("page overflow-x", over)
        for rid in ("esfr1", "esfr2"):
            pg.evaluate("(id) => { const el=document.getElementById(id);"
                        " const sec=el.closest('.ch-sec'); if(sec) sec.style.contentVisibility='visible';"
                        " el.scrollIntoView({block:'start'}); }", rid)
            pg.wait_for_timeout(1800)
            info = pg.evaluate("""(id)=>{const el=document.getElementById(id);
                const cv=el.querySelector('canvas'); const r=cv.getBoundingClientRect();
                return {w:Math.round(r.width),h:Math.round(r.height),tag:el.offsetHeight,
                        over:el.scrollWidth-el.clientWidth};}""", rid)
            print(rid, json.dumps(info))
            path = os.path.join(OUT, f"cv-{rid}-{w}-{theme}-{tag}.png")
            pg.locator(f"#{rid} canvas").screenshot(path=path)
            print("saved", path)
        print("errors", errs[:6])
        b.close()
    h.shutdown()


if __name__ == "__main__":
    main()
