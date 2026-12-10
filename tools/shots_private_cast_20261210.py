#!/usr/bin/env python3
"""preview-private.html 「0화 등장인물 카드」 실화면 검수 (2026-12-10).

GitHub API 호출을 로컬 fire-study-private-design 파일로 가로채서,
토큰 없이 실제 episode.json 으로 카드가 그려지는지 확인한다.

    LD_LIBRARY_PATH=/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu \
      python3 tools/shots_private_cast_20261210.py
"""
import hashlib
import json
import os
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.path.join(os.path.dirname(ROOT), "fire-study-private-design")
OUT = "/workspace/tmp-cast-1210"
PORT = 8807

EPS = ["2026-12-09-intro-tue-b", "2026-12-09-intro-thu-a", "2026-12-10-serial-a"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def gh_route(route):
    url = route.request.url
    if "/contents/" not in url:
        return route.continue_()
    rel = unquote(url.split("/contents/", 1)[1].split("?")[0])
    fs = os.path.join(PRIVATE, rel)
    if os.path.isdir(fs):
        items = []
        for name in sorted(os.listdir(fs)):
            p = os.path.join(fs, name)
            items.append({
                "name": name, "path": rel + "/" + name, "type": "dir" if os.path.isdir(p) else "file",
                "sha": hashlib.sha1((p + str(os.path.getmtime(p))).encode()).hexdigest(),
                "size": os.path.getsize(p) if os.path.isfile(p) else 0,
            })
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(items))
    if os.path.isfile(fs) and fs.endswith(".json"):
        with open(fs, "rb") as f:
            return route.fulfill(status=200, content_type="text/plain; charset=utf-8", body=f.read())
    return route.fulfill(status=404, content_type="application/json", body='{"message":"Not Found"}')


def main():
    from playwright.sync_api import sync_playwright

    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    rows = []
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for vw, theme in ((390, "light"), (390, "dark"), (760, "light")):
            ctx = b.new_context(viewport={"width": vw, "height": 900}, device_scale_factor=2)
            ctx.add_init_script(
                "try{localStorage.setItem('fx_private_gh_token','test-token');"
                "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
                "localStorage.setItem('fx_theme','" + theme + "');}catch(e){}"
            )
            ctx.route("https://api.github.com/**", gh_route)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html?ep={EPS[0]}", wait_until="load", timeout=60000)
            pg.wait_for_timeout(3500)
            info = pg.evaluate("""() => {
              const box = document.querySelector('.wt-cast');
              const cards = [...document.querySelectorAll('.wt-cast-card')];
              return {
                has: !!box,
                n: cards.length,
                names: cards.map(c => (c.querySelector('.wt-cast-name b')||{}).textContent),
                roles: cards.map(c => (c.querySelector('.role')||{}).textContent),
                ages: cards.map(c => (c.querySelector('.age')||{}).textContent),
                cols: box ? getComputedStyle(box.querySelector('.wt-cast-grid')).gridTemplateColumns : '',
                top: box ? Math.round(box.getBoundingClientRect().top) : null,
                scrollW: document.documentElement.scrollWidth
              };
            }""")
            rows.append({"vw": vw, "theme": theme, **info})
            tag = f"{vw}-{theme}"
            if info["has"]:
                pg.evaluate("() => document.querySelector('.wt-cast').scrollIntoView({block:'start'})")
                pg.wait_for_timeout(400)
            pg.screenshot(path=f"{OUT}/{tag}-cast.png")
            ctx.close()

        # cast 없는 회차(본편)에서는 그리지 않는지 — index.json 만 주고 회차는 열지 않음
        ctx = b.new_context(viewport={"width": 390, "height": 900}, device_scale_factor=2)
        ctx.add_init_script("try{localStorage.setItem('fx_private_gh_token','test-token');localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));}catch(e){}")
        ctx.route("https://api.github.com/**", gh_route)
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html?ep={EPS[2]}", wait_until="load", timeout=60000)
        pg.wait_for_timeout(3000)
        rows.append({"vw": 390, "theme": "light", "ep2": EPS[2],
                     **pg.evaluate("() => ({ has: !!document.querySelector('.wt-cast'), n: document.querySelectorAll('.wt-cast-card').length, names: [...document.querySelectorAll('.wt-cast-name b')].map(x=>x.textContent) })")})
        pg.screenshot(path=f"{OUT}/ep2-cast.png")
        ctx.close()
        b.close()
    httpd.shutdown()
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    if errs:
        print("\n페이지 예외:", errs[:5])
    print("\n저장:", OUT)


if __name__ == "__main__":
    main()
