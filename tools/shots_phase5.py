#!/usr/bin/env python3
"""5차 대개편 — 핵심 화면 스크린샷 + 웹툰 뷰어 실렌더 검증 (2026-12-09)

    LD_LIBRARY_PATH=... python3 tools/shots_phase5.py

· GitHub API 를 가로채 비공개 저장소의 실제 회차(2026-12-10-serial-a)를 그려 본다.
  (토큰 없이도 뷰어 로직·문자열 JSON 파싱·미니 체크를 실제 화면으로 확인)
· 결과: downloads/phase5-2026-12-09/*.png
"""
import base64
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIV = ROOT.parent / "fire-study-private"
OUT = Path("/workspace/downloads/phase5-2026-12-09")
PORT = 8793
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"

# 1×1 PNG (회차 그림 자리에 넣는다 — 레이아웃·레이어 확인용)
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def gh_handler(route):
    url = route.request.url
    path = url.split("/contents/", 1)[1].split("?")[0] if "/contents/" in url else ""
    path = path.replace("%20", " ")
    target = PRIV / path
    headers = {"access-control-allow-origin": "*"}
    if path.endswith(".json") and target.is_file():
        route.fulfill(status=200, body=target.read_bytes(),
                      headers={**headers, "content-type": "application/vnd.github.raw"})
        return
    if path.endswith(".json"):
        route.fulfill(status=404, body=b'{"message":"Not Found"}', headers=headers)
        return
    if target.is_dir():
        items = []
        for f in sorted(target.iterdir())[:400]:
            items.append({"path": path.rstrip("/") + "/" + f.name, "name": f.name,
                          "sha": "sha-" + f.name, "type": "file"})
        route.fulfill(status=200, body=json.dumps(items).encode(), headers={**headers, "content-type": "application/json"})
        return
    route.fulfill(status=200, body=PNG, headers={**headers, "content-type": "image/png"})


def main():
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    httpd = serve()
    shots = []
    errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()

        def open_page(path, width=400, height=1500, dark=False, wait=1800, gh=False):
            ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));"
                "if(%s)localStorage.setItem('fx_theme','dark');else localStorage.removeItem('fx_theme');"
                "localStorage.setItem('fx_private_gh_token','github_pat_testtoken0000000000000000000000000000000000000000000000000000');"
                "}catch(e){}" % (PASS_HASH, "true" if dark else "false")
            )
            if gh:
                ctx.route("https://api.github.com/**", gh_handler)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(path + ": " + str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/{path}", wait_until="load", timeout=60000)
            pg.wait_for_timeout(wait)
            return ctx, pg

        def shot(pg, name, full=True, scroll_to=None):
            if scroll_to:
                pg.evaluate("(y)=>window.scrollTo(0,y)", scroll_to)
                pg.wait_for_timeout(500)
            f = OUT / (name + ".png")
            pg.screenshot(path=str(f), full_page=full)
            shots.append(str(f))
            print("  📸", f)

        print("[홈]")
        ctx, pg = open_page("home.html", height=1400)
        shot(pg, "01-home-routine", full=False)
        ctx.close()

        print("[교안]")
        ctx, pg = open_page("study.html", height=1400, wait=2400)
        shot(pg, "02-study-pairs", full=False)
        pg.evaluate("() => document.querySelector('.fx5-skel').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(500)
        shot(pg, "03-study-skeleton", full=False)
        pg.evaluate("() => document.getElementById('adt1').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(400)
        pg.click("[data-sim-bad='adt1']")
        pg.wait_for_timeout(600)
        shot(pg, "04-study-sim-bad", full=False)
        ctx.close()

        print("[라디오]")
        ctx, pg = open_page("radio.html", height=1500, wait=2200)
        pg.evaluate("() => { const d=document.querySelector('#ep-1209 .fx-radio-mini'); if(d) d.open=true; }")
        pg.evaluate("() => document.querySelector('#ep-1209 .fx5-rp').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(600)
        shot(pg, "05-radio-player-mini", full=False)
        ctx.close()

        print("[서술형]")
        ctx, pg = open_page("essay.html", height=1600, wait=2200)
        pg.evaluate("() => document.querySelector('.pace').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(500)
        shot(pg, "06-essay-pace-penalty", full=False)
        ctx.close()

        print("[웹툰 뷰어 · 실제 회차]")
        ctx, pg = open_page("preview-private.html?ep=2026-12-10-serial-a", width=400, height=1600, wait=4000, gh=True)
        dia = pg.locator(".wt-cmp--dia").count()
        cmp_ = pg.locator(".wt-cmp").count()
        raw = pg.evaluate("() => document.body.innerText.indexOf('\"title\"')")
        chk = pg.locator(".wt-check").count()
        tools = pg.locator("#pvTools [data-wt-panel]").count()
        print(f"    도해 카드 {dia} · 비교 카드 {cmp_} · 미니 체크 {chk} · 도구 {tools} · 원문 노출 위치 {raw}")
        if dia < 1 or raw >= 0:
            errors.append("웹툰 도해 렌더 실패(카드 %d, 원문 %d)" % (dia, raw))
        pg.evaluate("() => document.querySelector('.wt-cmp--dia').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(600)
        shot(pg, "07-webtoon-diagram", full=False)
        pg.evaluate("() => { const t=document.getElementById('pvTools'); if(t) t.scrollIntoView({block:'start'}); }")
        pg.wait_for_timeout(400)
        pg.click("[data-wt-panel='bookmark']")
        pg.wait_for_timeout(400)
        shot(pg, "08-webtoon-tools", full=False)
        # 목록 보기
        pg.click("#pvListBtn")
        pg.wait_for_timeout(900)
        shot(pg, "09-webtoon-list", full=False)
        # 미니 체크
        pg.click("#pvListBtn")
        pg.wait_for_timeout(700)
        pg.evaluate("() => { const c=document.querySelector('.wt-check'); if(c) c.scrollIntoView({block:'center'}); }")
        pg.wait_for_timeout(500)
        shot(pg, "10-webtoon-minicheck", full=False)
        ctx.close()

        print("[다크 모드]")
        ctx, pg = open_page("home.html", height=1200, dark=True)
        shot(pg, "11-home-dark", full=False)
        ctx.close()
        ctx, pg = open_page("study.html", height=1200, dark=True, wait=2200)
        shot(pg, "12-study-dark", full=False)
        ctx.close()

        browser.close()
    httpd.shutdown()

    print("\n스크린샷", len(shots), "장 →", OUT)
    if errors:
        print("문제:")
        for e in errors:
            print("  ❌", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
