#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3차 패치 화면 증거 — 상단·암기모드·조문팝업·시뮬레이터·라디오·웹툰 컷."""
import json, os, re, subprocess, sys, time, hashlib, mimetypes, urllib.parse
from playwright.sync_api import sync_playwright

ROOT = "/workspace/work/fire-quiz"
PRIV = "/workspace/work/fire-study-private"
OUT = "/workspace/downloads/phase3-2026-12-08"
PORT = 8781
BASE = "http://127.0.0.1:%d/" % PORT
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
os.makedirs(OUT, exist_ok=True)

srv = subprocess.Popen([sys.executable, "/workspace/tmp/rangeserver.py", ROOT, str(PORT)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)

AUTH = ("localStorage.setItem('fxAuth.v1',JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));"
        "localStorage.setItem('fx_theme','%s');localStorage.removeItem('fx_hide_num');")


def api(route, request):
    u = urllib.parse.urlparse(request.url)
    m = re.match(r"^/repos/[^/]+/[^/]+/contents/(.*)$", u.path)
    if not m:
        return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
    rel = urllib.parse.unquote(m.group(1))
    full = os.path.normpath(os.path.join(PRIV, rel))
    if not full.startswith(PRIV):
        return route.fulfill(status=404, body="{}")
    if os.path.isdir(full):
        items = [{"path": rel.rstrip("/") + "/" + n, "name": n,
                  "sha": hashlib.sha1(n.encode()).hexdigest(),
                  "type": "dir" if os.path.isdir(os.path.join(full, n)) else "file"} for n in os.listdir(full)]
        return route.fulfill(status=200, body=json.dumps(items), headers={"content-type": "application/json"})
    if not os.path.exists(full):
        return route.fulfill(status=404, body="{}")
    data = open(full, "rb").read()
    if "raw" in (request.headers.get("accept") or ""):
        return route.fulfill(status=200, body=data,
                             headers={"content-type": mimetypes.guess_type(full)[0] or "application/octet-stream"})
    return route.fulfill(status=200, body=json.dumps({"path": rel, "sha": hashlib.sha1(data).hexdigest()}),
                         headers={"content-type": "application/json"})


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name + ".png"))
    print("saved", name)


with sync_playwright() as p:
    br = p.chromium.launch()

    # ── study ───────────────────────────────────────────────
    for theme in ("light", "dark"):
        for w, tag in ((400, "mobile"), (1280, "desktop")):
            ctx = br.new_context(viewport={"width": w, "height": 900 if w == 400 else 1000})
            pg = ctx.new_page()
            pg.add_init_script(AUTH % (PASS_HASH, theme))
            pg.goto(BASE + "study.html", wait_until="load")
            pg.wait_for_timeout(1800)
            pg.evaluate("window.scrollTo(0,0)")
            pg.wait_for_timeout(300)
            shot(pg, "01-study-top-%s-%s" % (tag, theme))
            ctx.close()

    # 암기 모드 ON · 조문 팝업 · 시뮬레이터 (라이트 모바일)
    ctx = br.new_context(viewport={"width": 400, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script(AUTH % (PASS_HASH, "light"))
    pg.goto(BASE + "study.html", wait_until="load")
    pg.wait_for_timeout(1600)
    pg.evaluate("document.querySelector('.fx-hide-btn').click()")
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('.sheet-head').scrollIntoView()")
    pg.wait_for_timeout(400)
    shot(pg, "02-study-hide-on-mobile-light")
    pg.evaluate("document.querySelector('.fx-hide-btn').click()")
    pg.wait_for_timeout(400)

    pg.evaluate("document.querySelector('.round-panel:not([hidden]) .fx-clause').click()")
    pg.wait_for_timeout(700)
    shot(pg, "03-study-clause-modal-mobile-light")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)

    pg.evaluate("""() => { var r=document.getElementById('pw3Ar'); r.value=5; r.dispatchEvent(new Event('input',{bubbles:true}));
        var v=document.getElementById('pw3Vr'); v.value=400; v.dispatchEvent(new Event('input',{bubbles:true}));
        document.getElementById('pw3Play').click(); }""")
    pg.wait_for_timeout(2600)
    pg.evaluate("document.getElementById('pw3').scrollIntoView()")
    pg.wait_for_timeout(400)
    shot(pg, "04-study-sim3-opening5-mobile-light")
    ctx.close()

    # ── radio ───────────────────────────────────────────────
    for theme in ("light", "dark"):
        for w, tag in ((400, "mobile"), (1280, "desktop")):
            ctx = br.new_context(viewport={"width": w, "height": 900 if w == 400 else 1000})
            pg = ctx.new_page()
            pg.add_init_script(AUTH % (PASS_HASH, theme))
            pg.goto(BASE + "radio.html", wait_until="load")
            pg.wait_for_timeout(1400)
            pg.evaluate("document.querySelector('#ep-1208 .part').scrollIntoView()")
            pg.wait_for_timeout(400)
            shot(pg, "05-radio-jump-%s-%s" % (tag, theme))
            ctx.close()

    # ── preview-private ─────────────────────────────────────
    for theme in ("light", "dark"):
        for w, tag in ((400, "mobile"), (1280, "desktop")):
            ctx = br.new_context(viewport={"width": w, "height": 900 if w == 400 else 1000})
            pg = ctx.new_page()
            pg.add_init_script(AUTH % (PASS_HASH, theme))
            pg.add_init_script("localStorage.setItem('fx_private_gh_token','stub');")
            pg.route("https://api.github.com/**", api)
            pg.goto(BASE + "preview-private.html?ep=2026-12-08-serial-a", wait_until="load")
            pg.wait_for_timeout(3000)
            pg.evaluate("""() => { var e=document.querySelector('.wt-exam'); if(e){ e.open=true; e.scrollIntoView(); } }""")
            pg.wait_for_timeout(500)
            shot(pg, "06-webtoon-exam-%s-%s" % (tag, theme))
            ctx.close()

    br.close()

srv.terminate()
print("done")
