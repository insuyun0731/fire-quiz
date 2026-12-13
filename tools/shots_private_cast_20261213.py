#!/usr/bin/env python3
"""preview-private.html 「0화 등장인물」 사진 카드 실화면 검수 (2026-12-13).

cast[].img 로 들어온 0화 컷 사진이 실제로 그려지는지, 2열 그리드·테마별
레이아웃이 깨지지 않는지, 관계·외형 줄글이 사라졌는지 확인한다.
GitHub API 호출을 로컬 fire-study-private 체크아웃으로 가로채 토큰 없이 본다.

    python3 tools/shots_private_cast_20261213.py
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
PRIVATE = os.path.join(os.path.dirname(ROOT), "fire-study-private")
OUT = "/workspace/handoffs/🖼️-전-14편-0화-캐릭터-사진-간략-성격-카드-반영/shots"
PORT = 8813

EPS = [
    "2026-12-09-intro-mon-a",     # 4인 · webtoons/ 전체 경로형
    "2026-12-09-intro-sun-a",     # 5인 · 한 컷에 둘이 함께
    "2026-12-09-intro-wed-a",     # 3인
    "2026-12-13-intro-fri-a",     # 9컷 신작(12:00 공개)
    "2026-12-13-intro-sat-b",     # 9컷 신작(12:00 공개)
]
VIEWS = [(390, "light"), (390, "dark"), (760, "light")]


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
                "name": name, "path": rel + "/" + name,
                "type": "dir" if os.path.isdir(p) else "file",
                "sha": hashlib.sha1((p + str(os.path.getmtime(p))).encode()).hexdigest(),
                "size": os.path.getsize(p) if os.path.isfile(p) else 0,
            })
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(items))
    if os.path.isfile(fs):
        ctype = "image/jpeg" if fs.lower().endswith((".jpg", ".jpeg")) else "text/plain; charset=utf-8"
        with open(fs, "rb") as f:
            return route.fulfill(status=200, content_type=ctype, body=f.read())
    return route.fulfill(status=404, content_type="application/json", body='{"message":"Not Found"}')


INIT = (
    "try{localStorage.setItem('fx_private_gh_token','test-token');"
    "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
    "localStorage.setItem('fx_theme','%s');}catch(e){try{localStorage.clear();}catch(e2){}}"
)

PROBE = """() => {
  const box = document.querySelector('.wt-cast');
  if (!box) return { has: false };
  const grid = box.querySelector('.wt-cast-grid');
  const cards = [...box.querySelectorAll('.wt-cast-card')];
  return {
    has: true,
    n: cards.length,
    cols: getComputedStyle(grid).gridTemplateColumns,
    names: cards.map(c => (c.querySelector('.wt-cast-name b') || {}).textContent),
    roles: cards.map(c => (c.querySelector('.role') || {}).textContent),
    persona: cards.map(c => (c.querySelector('.wt-cast-line') || {}).textContent),
    imgs: cards.map(c => {
      const im = c.querySelector('.wt-cast-photo img');
      return im ? { src: (im.currentSrc || im.src).slice(0, 24), w: im.naturalWidth, h: im.naturalHeight,
                    fit: getComputedStyle(im).objectFit, pos: getComputedStyle(im).objectPosition } : null;
    }),
    photoBox: (() => { const p = cards[0] && cards[0].querySelector('.wt-cast-photo'); if (!p) return null;
      const r = p.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })(),
    leftover: {
      rel: box.querySelectorAll('.wt-cast-line.rel').length,
      look: box.querySelectorAll('.wt-cast-look').length,
      ava: box.querySelectorAll('.wt-cast-ava').length
    },
    scrollW: document.documentElement.scrollWidth,
    cardH: cards.length ? Math.round(cards[0].getBoundingClientRect().height) : 0
  };
}"""


def main():
    from playwright.sync_api import sync_playwright

    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    rows, errs = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for ep in EPS:
            for vw, theme in VIEWS:
                ctx = b.new_context(viewport={"width": vw, "height": 900}, device_scale_factor=2)
                ctx.add_init_script(INIT % theme)
                ctx.route("https://api.github.com/**", gh_route)
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html?ep={ep}", wait_until="load", timeout=60000)
                pg.wait_for_timeout(3000)
                info = pg.evaluate(PROBE)
                rows.append({"ep": ep, "vw": vw, "theme": theme, **info})
                if info.get("has"):
                    pg.evaluate("() => document.querySelector('.wt-cast').scrollIntoView({block:'start'})")
                    pg.wait_for_timeout(900)
                    pg.screenshot(path=f"{OUT}/{ep.replace('-intro-','_')}-{vw}-{theme}.png")
                ctx.close()
        b.close()
    httpd.shutdown()
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    if errs:
        print("\n페이지 예외:", errs[:5])
    print("\n저장:", OUT)


if __name__ == "__main__":
    main()
