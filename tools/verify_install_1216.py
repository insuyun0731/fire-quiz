#!/usr/bin/env python3
"""2026-12-16 설치 검증 — 로컬 서버 + headless Chromium.

· study.html 기본 회차가 2026-12-16(제20장 분말소화설비)인지, 패널·시뮬 2개·검수표·S펜 필기 버튼·시뮬 허브 줄이 살아 있는지
· 400 라이트/다크, 1480 풀와이드에서 가로 넘침이 없는지, 콘솔 오류가 없는지
· sims/sim-2026-12-16.html 단독 파일도 400 다크로 확인
"""
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8816
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, url, width, theme, scroll in [
            ("study-1216-400-dark", "study.html", 400, "dark", 0),
            ("study-1216-400-light", "study.html", 400, "light", 0),
            ("study-1216-tablet-1480", "study.html", 1480, "light", 0),
            ("sim-1216-400-dark", "sims/sim-2026-12-16.html", 400, "dark", 0),
            ("sim-1216-tablet-1480", "sims/sim-2026-12-16.html", 1480, "light", 0),
        ]:
            ctx = browser.new_context(viewport={"width": width, "height": 1000}, device_scale_factor=2)
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));"
                "localStorage.setItem('fxTheme','%s');localStorage.setItem('fq-theme','%s');}catch(e){}"
                % (PASS_HASH, theme, theme)
            )
            page = ctx.new_page()
            errs, warns = [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: (errs if m.type == "error" else warns).append(m.text[:200]))
            try:
                page.goto(f"http://127.0.0.1:{PORT}/{url}", wait_until="load", timeout=60000)
            except Exception as e:  # noqa: BLE001
                print("FATAL", name, e)
                ctx.close()
                continue
            page.wait_for_timeout(2500)
            info = page.evaluate(
                """() => {
                  const q = s => document.querySelector(s);
                  const vis = e => !!e && !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
                  const panel = q('.round-panel[data-round-id="2026-12-16"]');
                  const active = [...document.querySelectorAll('.round-panel')].find(p => !p.classList.contains('hidden'));
                  const de = document.documentElement;
                  return {
                    theme: de.getAttribute('data-theme') || de.className,
                    panelExists: !!panel,
                    panelVisible: vis(panel),
                    activeRound: active ? active.getAttribute('data-round-id') : null,
                    h1: (q('h1')||{}).textContent?.trim().slice(0,60) || null,
                    sims: [vis(q('#pwd1')), vis(q('#pwd2'))],
                    inspectionMount: !!q('[data-inspection-mount][data-inspection-src="#fx-inspection-data-1216"]'),
                    inspectionBtn: vis([...document.querySelectorAll('button,a')].find(b => /검수표|검수/.test(b.textContent||''))),
                    penBtn: vis(q('.fx-pen-btn')),
                    hubBar: vis(q('.sim-hub-bar')),
                    soloBar: vis(q('.sim-hub-bar--solo')),
                    overflowX: de.scrollWidth - de.clientWidth,
                    bodyW: de.clientWidth, scrollW: de.scrollWidth,
                    wide: (q('.container')||{}).getBoundingClientRect ? Math.round(q('.container').getBoundingClientRect().width) : null,
                    simCards: document.querySelectorAll('.sim-card').length,
                    iwHref: (q('link[rel=stylesheet]')||{}).getAttribute?.('href') || null
                  };
                }"""
            )
            path = os.path.join(OUT, name + ".png")
            page.screenshot(path=path)
            results.append((name, info, errs[:5], path))
            ctx.close()
        browser.close()
    httpd.shutdown()
    for name, info, errs, path in results:
        print("==", name)
        print("   ", info)
        print("    errors:", errs)
        print("    shot:", path)


if __name__ == "__main__":
    main()
