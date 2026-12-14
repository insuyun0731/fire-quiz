#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""입체 3D ESFR 시뮬레이터 기능 검증 — 중첩 방향·배연팬·경사·스키핑·타임라인·층고 연동.

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_iso3d.py
"""
import os, sys, json, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8833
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
    fails = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 1120, "height": 1000}, device_scale_factor=2)
        c.add_init_script(AUTH % "light")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=90000)
        pg.wait_for_timeout(2500)
        pg.evaluate("() => document.querySelectorAll('.pagenav,.topbar').forEach(e=>e.remove())")

        def ev(js, arg=None):
            return pg.evaluate(js) if arg is None else pg.evaluate(js, arg)

        def show(rid):
            pg.evaluate("(id)=>{const el=document.getElementById(id);const sec=el.closest('.ch-sec');"
                        "if(sec)sec.style.contentVisibility='visible';el.scrollIntoView({block:'center'});}", rid)
            pg.wait_for_timeout(700)

        # ── 1. 보 간격 → 중첩 감소 / 사각지대 증가 ──
        show("esfr2")
        seq = []
        for a in (1.2, 1.8, 2.4, 3.0, 3.4):
            ev("(v)=>{const r=document.getElementById('es2Ar');r.value=v;r.dispatchEvent(new Event('input',{bubbles:true}));}", a)
            pg.wait_for_timeout(220)
            st = ev("() => window.__esfr2()")
            seq.append((a, st["overlapPct"], st["deadPct"]))
        print("overlap/dead by a:", seq)
        for i in range(1, len(seq)):
            if seq[i][1] > seq[i - 1][1] + 0.01:
                fails.append(f"중첩이 간격과 함께 증가: a={seq[i][0]} {seq[i-1][1]}→{seq[i][1]}")
        if seq[-1][1] >= seq[0][1]:
            fails.append("중첩이 간격 확대에도 줄지 않음")
        if seq[-1][2] <= seq[0][2]:
            fails.append("사각지대가 간격 확대에도 늘지 않음")

        # ── 2. 배연팬 ON → 감열체 74 ℃ 미도달(미작동) ──
        show("esfr2")
        ev("() => {const r=document.getElementById('es2Ar');r.value=1.8;r.dispatchEvent(new Event('input',{bubbles:true}));}")
        pg.wait_for_timeout(200)
        ev("() => document.getElementById('es2Fan').click()")
        pg.wait_for_timeout(200)
        ev("() => document.getElementById('es2Play').click()")
        pg.wait_for_timeout(9000)
        fan = ev("() => window.__esfr2()")
        print("fan ON:", json.dumps({k: fan[k] for k in ("fan", "t", "outcome", "openOrder", "temps")}, ensure_ascii=False))
        if fan["openOrder"]:
            fails.append("배연팬 ON 인데 헤드가 개방됨")
        if max(fan["temps"]) >= 74:
            fails.append("배연팬 ON 인데 감열체가 74 ℃ 도달")
        ev("() => {document.getElementById('es2Fan').click(); document.getElementById('es2Reset').click();}")
        pg.wait_for_timeout(300)

        # ── 3. 경사 초과 → 높은 쪽 헤드가 먼저 개방 ──
        show("esfr2")
        ev("() => document.querySelector('#es2Presets .pw-btn[data-pre=slope]').click()")
        pg.wait_for_timeout(250)
        ev("() => document.getElementById('es2Play').click()")
        pg.wait_for_timeout(5000)
        slope = ev("() => window.__esfr2()")
        print("slope 12deg:", json.dumps({k: slope[k] for k in ("openOrder", "temps", "outcome")}, ensure_ascii=False))
        if not slope["openOrder"]:
            fails.append("경사 초과에서 헤드 개방 없음")
        elif slope["openOrder"][0] == 1:
            fails.append("경사 초과인데 화원 위 헤드가 먼저 열림(쏠림 미구현)")
        ev("() => document.getElementById('es2Reset').click()")
        pg.wait_for_timeout(300)

        # ── 4. 스키핑 → 옆 헤드 냉각 48 ℃, 건너뜀 ──
        show("esfr2")
        ev("() => document.querySelector('#es2Presets .pw-btn[data-pre=skip]').click()")
        pg.wait_for_timeout(250)
        ev("() => document.getElementById('es2Play').click()")
        pg.wait_for_timeout(5000)
        skip = ev("() => window.__esfr2()")
        print("skip:", json.dumps({k: skip[k] for k in ("openOrder", "skipped", "temps", "outcome")}, ensure_ascii=False))
        if not skip["skipped"]:
            fails.append("이격 미달에서 스키핑이 발생하지 않음")
        else:
            wet_t = min(skip["temps"])
            if wet_t > 60:
                fails.append(f"적신 감열부 온도가 48 ℃ 로 내려가지 않음({wet_t})")
        ev("() => document.getElementById('es2Reset').click()")
        pg.wait_for_timeout(300)

        # ── 5. 시뮬레이터 ① 타임라인·감열·개방·층고 연동 ──
        show("esfr1")
        e1a = ev("() => window.__esfr1()")
        ev("() => {const r=document.getElementById('es1Hr');r.value=16.2;r.dispatchEvent(new Event('input',{bubbles:true}));}")
        pg.wait_for_timeout(250)
        e1b = ev("() => window.__esfr1()")
        print("es1 ceiling 12.2→16.2:", e1a["H"], e1b["H"], "SH", e1a["SH"], e1b["SH"])
        if abs(e1b["H"] - 16.2) > 0.15 or abs(e1b["SH"] - e1a["SH"]) > 0.01:
            fails.append("천장 슬라이더가 저장높이까지 늘림")
        show("esfr1")
        ev("() => document.querySelector('#es1Presets .pw-btn[data-pre=normal]').click()")
        pg.wait_for_timeout(200)
        ev("() => document.getElementById('es1Play').click()")
        pg.wait_for_timeout(1200)
        m1 = ev("() => window.__esfr1()")
        pg.wait_for_timeout(4000)
        m2 = ev("() => window.__esfr1()")
        print("es1 t:", m1["t"], "→", m2["t"], "bulb", m1["bulb"], "→", m2["bulb"], "open", m2["open"], "outcome", m2["outcome"])
        if m2["t"] <= m1["t"]:
            fails.append("경과 시간이 진행하지 않음")
        if not m2["open"] or m2["bulb"] < 74:
            fails.append("감열체가 74 ℃ 에 닿아도 개방되지 않음")

        tl = ev("() => {const f=document.getElementById('es1Tl');return f?f.style.width:'';}")
        marks = ev("() => Array.prototype.filter.call(document.querySelectorAll('#es1Marks span'), s=>s.classList.contains('on')).length")
        print("timeline width", tl, "marks on", marks)
        if not tl or tl == "0.00%":
            fails.append("타임라인 진행 바가 움직이지 않음")

        # 실시간 시계가 남아 있지 않은지
        clk = ev("() => document.getElementById('es1Clk').textContent")
        print("es1 clock text", clk)
        if clk.count(":") != 1:
            fails.append("경과 시간 표시 아님")

        # ── 6. 라이트·다크 캡처 + 넘침 ──
        ev("() => document.getElementById('es1Reset').click()")
        pg.wait_for_timeout(300)
        for rid in ("esfr1", "esfr2"):
            pg.evaluate("(id)=>{const el=document.getElementById(id);const sec=el.closest('.ch-sec');"
                        "if(sec)sec.style.contentVisibility='visible';el.scrollIntoView({block:'start'});}", rid)
            pg.wait_for_timeout(900)
        print("page overflow", ev("() => document.documentElement.scrollWidth - document.documentElement.clientWidth"))
        print("errors", errs[:6])
        b.close()
    h.shutdown()
    print(json.dumps({"fails": fails}, ensure_ascii=False))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
