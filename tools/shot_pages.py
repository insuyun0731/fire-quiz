#!/usr/bin/env python3
"""국소 스크린샷 — 로컬 서버 + headless Chromium.

    python3 tools/shot_pages.py out_dir page.html[:400] [page2.html ...]

· 400px 폰 폭(기본)으로 열고, 옵션 :scrollY 로 스크롤 위치를 준다.
· auth-gate 통과용 localStorage 해시를 심는다(audit_site.py 와 같은 값).
"""
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    out = sys.argv[1]
    specs = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for spec in specs:
            parts = spec.split(":")
            page_name = parts[0]
            width = int(parts[1]) if len(parts) > 1 else 400
            scroll_y = int(parts[2]) if len(parts) > 2 else 0
            ctx = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=2)
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}" % PASS_HASH
            )
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            try:
                page.goto(f"http://127.0.0.1:{PORT}/{page_name}", wait_until="load", timeout=45000)
            except Exception as e:  # noqa: BLE001
                print("FATAL", page_name, e)
                ctx.close()
                continue
            page.wait_for_timeout(1500)
            if scroll_y:
                page.evaluate("y => window.scrollTo(0, y)", scroll_y)
                page.wait_for_timeout(500)
            base = os.path.splitext(os.path.basename(page_name))[0]
            suffix = "" if (width == 400 and not scroll_y) else f"-{width}" + (f"-y{scroll_y}" if scroll_y else "")
            path = os.path.join(out, f"{base}{suffix}.png")
            page.screenshot(path=path)
            print("SHOT", path, "errors:", errs[:3])
            ctx.close()
        browser.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
