#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""최종 캡처 — 1120px 입체 3D 정상 진압 / 경사·보 구획·스키핑, 400px 라이트·다크 확인."""
import os, sys, json, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8835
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
    with sync_playwright() as p:
        b = p.chromium.launch()
        # ── 1120 라이트 · 대표 캡처 ──
        c = b.new_context(viewport={"width": 1120, "height": 1900}, device_scale_factor=2)
        c.add_init_script(AUTH % "light")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=90000)
        pg.wait_for_timeout(2500)
        pg.evaluate("() => document.querySelectorAll('.pagenav,.topbar').forEach(e=>e.remove())")

        def show(rid):
            pg.evaluate("(id)=>{const el=document.getElementById(id);const sec=el.closest('.ch-sec');"
                        "if(sec)sec.style.contentVisibility='visible';el.scrollIntoView({block:'start'});}", rid)
            pg.wait_for_timeout(800)

        # 시뮬레이터 ① 정상 → 진압까지 재생
        show("esfr1")
        pg.evaluate("() => {document.querySelector('#es1Presets .pw-btn[data-pre=normal]').click();"
                    "document.getElementById('es1More').open=true;}")
        pg.wait_for_timeout(400)
        pg.evaluate("() => document.getElementById('es1Play').click()")
        pg.wait_for_timeout(11000)
        st1 = pg.evaluate("() => window.__esfr1()")
        print("sim1", json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in st1.items()}, ensure_ascii=False))
        def shot(rid, name):
            pg.evaluate("(id)=>{const el=document.getElementById(id);el.scrollIntoView({block:'start'});}", rid)
            pg.wait_for_timeout(600)
            box = pg.evaluate("(id)=>{const r=document.getElementById(id).getBoundingClientRect();"
                              "return {x:Math.max(0,r.x),y:Math.max(0,r.y),width:r.width,height:r.height};}", rid)
            vh = pg.viewport_size["height"]
            h = min(box["height"], vh - box["y"] - 8)
            pg.screenshot(path=os.path.join(OUT, name),
                          clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": h})
        shot("esfr1", "study-1214-iso3d-sim1.png")
        print("saved sim1")

        # 시뮬레이터 ② 경사 12° + 보 3.0×10(28 ㎡ 초과)
        show("esfr2")
        pg.evaluate("() => {const a=document.getElementById('es2Ar');a.value=3.0;a.dispatchEvent(new Event('input',{bubbles:true}));}")
        pg.wait_for_timeout(250)
        pg.evaluate("() => {const b2=document.getElementById('es2Br');b2.value=10;b2.dispatchEvent(new Event('input',{bubbles:true}));}")
        pg.wait_for_timeout(250)
        pg.evaluate("() => {const s=document.getElementById('es2Sr');s.value=12;s.dispatchEvent(new Event('input',{bubbles:true}));}")
        pg.wait_for_timeout(250)
        pg.evaluate("() => {document.getElementById('es2More').open=true; document.getElementById('es2Play').click();}")
        pg.wait_for_timeout(7000)
        st2 = pg.evaluate("() => window.__esfr2()")
        print("sim2", json.dumps(st2, ensure_ascii=False))
        pg.wait_for_timeout(300)
        shot("esfr2", "study-1214-iso3d-sim2.png")
        print("saved sim2")

        # 스키핑 장면도 한 장 (보조)
        pg.evaluate("() => {document.querySelector('#es2Presets .pw-btn[data-pre=skip]').click(); document.getElementById('es2Play').click();}")
        pg.wait_for_timeout(6000)
        pg.wait_for_timeout(300)
        shot("esfr2", "study-1214-iso3d-sim2-skip.png")
        print("sim2 skip", json.dumps(pg.evaluate("() => window.__esfr2()"), ensure_ascii=False))
        c.close()

        # ── 400px 라이트·다크 넘침·콘솔 ──
        for theme in ("light", "dark"):
            c2 = b.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2, is_mobile=True, has_touch=True)
            c2.add_init_script(AUTH % theme)
            p2 = c2.new_page()
            e2 = []
            p2.on("pageerror", lambda e: e2.append(str(e)[:200]))
            p2.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=90000)
            p2.wait_for_timeout(2200)
            over = p2.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            info = p2.evaluate("""() => ['esfr1','esfr2'].map(id=>{const el=document.getElementById(id);
                const cv=el.querySelector('canvas');const r=cv.getBoundingClientRect();
                return {id, w:Math.round(r.width), h:Math.round(r.height), tag:el.offsetHeight,
                        over:el.scrollWidth-el.clientWidth};})""")
            print(theme, "pageOverflow", over, json.dumps(info), "errs", e2[:3])
            if theme == "dark":
                p2.evaluate("() => {const el=document.getElementById('esfr1');const s=el.closest('.ch-sec');"
                            "if(s)s.style.contentVisibility='visible';el.scrollIntoView({block:'start'});}")
                p2.wait_for_timeout(900)
                p2.locator("#esfr1 canvas").screenshot(path=os.path.join(OUT, "study-1214-iso3d-sim1-400-dark.png"))
            c2.close()
        print("errs", errs[:5])
        b.close()
    h.shutdown()


if __name__ == "__main__":
    main()
