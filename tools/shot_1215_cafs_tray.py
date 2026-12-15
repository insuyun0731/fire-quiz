#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""⑤ 압축공기포 캔버스 확대 캡처 — 방출구·낙하 입자·트레이(ON/OFF), 믹싱챔버(OFF)."""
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
PORT = 8094
BASE = f"http://127.0.0.1:{PORT}/study.html"
TOKEN = ('{"v":1,"h":"b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",'
         '"exp":%d}') % (int(time.time() * 1000) + 86400000 * 30)


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    from playwright.sync_api import sync_playwright
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(H, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            for theme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": 1480, "height": 1000}, device_scale_factor=2)
                ctx.add_init_script("try{localStorage.setItem('fxAuth.v1', JSON.stringify(%s));"
                                    "localStorage.setItem('fx_theme','%s');}catch(e){}" % (TOKEN, theme))
                pg = ctx.new_page()
                pg.goto(BASE, wait_until="domcontentloaded", timeout=60000)
                pg.wait_for_timeout(2500)
                pg.evaluate("() => {const b=document.getElementById('fxUpdBanner'); if(b) b.remove();}")
                pg.evaluate("() => {const s=document.getElementById('foam1'); s.scrollIntoView({block:'center'});}")
                pg.evaluate("(n) => {const b=document.querySelector('#foam1 .pw-sysb[data-sys=\"'+n+'\"]'); b.click();}", 4)
                pg.click("#f1Play")
                pg.wait_for_timeout(600)

                def shot(name, lx0, ly0, lx1, ly1):
                    box = pg.locator("#foam1 canvas").bounding_box()
                    sc = box["width"] / 1000.0
                    clip = {"x": box["x"] + lx0 * sc, "y": box["y"] + ly0 * sc,
                            "width": (lx1 - lx0) * sc, "height": (ly1 - ly0) * sc}
                    pg.screenshot(path=str(DL / f"study-1215-{name}-{theme}.png"), clip=clip)
                    print("  ·", DL / f"study-1215-{name}-{theme}.png")

                pg.evaluate("(i) => {document.querySelectorAll('#f1Scen .pw-scen-btn')[i].click();}", 0)  # ON
                pg.wait_for_timeout(900)
                shot("zoom-cafs-on-tray", 540, 140, 720, 600)
                pg.evaluate("(i) => {document.querySelectorAll('#f1Scen .pw-scen-btn')[i].click();}", 2)  # OFF
                pg.wait_for_timeout(900)
                shot("zoom-cafs-off-tray", 540, 140, 720, 600)
                shot("zoom-cafs-off-chamber", 320, 260, 560, 540)
                ctx.close()
        finally:
            b.close()
            srv.shutdown()


if __name__ == "__main__":
    for cand in ("/workspace/.local/chromeflat", "/workspace/.libs"):
        if os.path.isdir(cand):
            os.environ["LD_LIBRARY_PATH"] = cand + ":" + os.environ.get("LD_LIBRARY_PATH", "")
            break
    main()
