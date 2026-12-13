#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-13 거실 제연설비 HMI 시뮬레이터(rs1·rs2) 검증 — 로컬 서버 + Playwright.
    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_study_1213_hmi.py"""
import json
import os
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8831
ROUND = "2026-12-13"
fails, oks = [], []


def ok(m, e=""):
    oks.append(m)
    print("  OK  " + m + ((" — " + str(e)) if e != "" else ""))


def bad(m, e=""):
    fails.append(m)
    print("  ✗   " + m + ((" — " + str(e)) if e != "" else ""))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    h = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return h


AUTH = ('try{localStorage.setItem("fxAuth.v1",JSON.stringify({v:1,h:"'
        'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"'
        ',exp:Date.now()+86400000}));localStorage.setItem("fire_study_round_v1","%s");'
        'localStorage.setItem("fx_theme","%s");}catch(e){}')


def set_range(pg, sel, val):
    pg.evaluate("""([s,v]) => { const el=document.querySelector(s); if(!el) return;
      el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true}));}""",
                [sel, val])
    pg.wait_for_timeout(220)


def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
        ctx.add_init_script(AUTH % (ROUND, "dark"))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("400/dark pageerror: " + str(e)[:300]))
        pg.on("console", lambda m: errors.append("console:" + m.text[:200])
              if (m.type == "error" and "Failed to load resource" not in m.text) else None)
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2800)

        print("[1] 회차·시뮬레이터 존재")
        cur = pg.evaluate("() => document.querySelector('.round-panel:not([hidden])').dataset.roundId")
        (ok if cur == ROUND else bad)("열린 회차", cur)
        n = pg.evaluate("() => ({a: !!document.getElementById('rs1'), b: !!document.getElementById('rs2'),"
                        " cv: document.querySelectorAll('#rs1Cv,#rs2Cv').length})")
        ok("rs1·rs2·캔버스", n)
        if not (n["a"] and n["b"] and n["cv"] == 2):
            bad("시뮬레이터/캔버스 누락", n)

        print("[2] rs1 — 수치·판정")
        base = pg.evaluate("""() => ({req:document.querySelector('#rs1Req').textContent,
            set:document.querySelector('#rs1Set').textContent, pct:document.querySelector('#rs1Pct').textContent,
            vd:document.querySelector('#rs1Vd').textContent,
            chips:[...document.querySelectorAll('#rs1 .pw-chip')].map(c=>c.textContent.trim())})""")
        ok("초기 400 ㎡", json.dumps(base, ensure_ascii=False)[:200])
        if base["req"] != "40,000" or base["vd"] != "충족":
            bad("초기 400 ㎡ 원 안이 40,000/충족 아님", base)
        set_range(pg, "#rs1Ar", 300)
        a300 = pg.evaluate("() => ({req:document.querySelector('#rs1Req').textContent, vd:document.querySelector('#rs1Vd').textContent, e3:document.querySelector('#rs1E3').textContent})")
        ok("300 ㎡", json.dumps(a300, ensure_ascii=False)[:160])
        if a300["req"] != "18,000":
            bad("300 ㎡ 기준배출량", a300)
        set_range(pg, "#rs1Ar", 60)
        a60 = pg.evaluate("() => document.querySelector('#rs1Req').textContent")
        ok("60 ㎡ 최소값", a60)
        if a60 != "5,000":
            bad("60 ㎡ 최소 5,000 아님", a60)
        set_range(pg, "#rs1Ar", 399)
        a399 = pg.evaluate("() => document.querySelector('#rs1Req').textContent")
        ok("399 ㎡ 경계", a399)
        if a399 != "23,940":
            bad("399 ㎡ 23,940 아님", a399)
        set_range(pg, "#rs1Ar", 400)
        pg.evaluate("() => document.querySelector('#rs1 [data-r1c=\"out\"]').click()")
        pg.wait_for_timeout(300)
        out = pg.evaluate("() => ({req:document.querySelector('#rs1Req').textContent, vd:document.querySelector('#rs1Vd').textContent})")
        ok("원 초과 400 ㎡", out)
        if out["req"] != "45,000":
            bad("원 초과 45,000 아님", out)
        set_range(pg, "#rs1Ar", 1200)
        na = pg.evaluate("() => ({req:document.querySelector('#rs1Req').textContent, vd:document.querySelector('#rs1Vd').textContent, chip:document.querySelector('#rs1ChipA').textContent})")
        ok("1,200 ㎡ 대상 아님", json.dumps(na, ensure_ascii=False)[:160])
        if na["vd"] != "대상 아님":
            bad("1,000 ㎡ 초과 판정", na)

        print("[3] rs1 — 프리셋·재생·초기화·효과음")
        pg.evaluate("() => document.querySelector('#rs1Bad').click()")
        pg.wait_for_timeout(400)
        b = pg.evaluate("() => ({set:document.querySelector('#rs1Set').textContent, req:document.querySelector('#rs1Req').textContent, vd:document.querySelector('#rs1Vd').textContent})")
        ok("단골 오답", b)
        if b["set"] != "21,600" or b["vd"] != "미달":
            bad("단골 오답 프리셋이 21,600/미달 아님", b)
        pg.evaluate("() => document.querySelector('#rs1Good').click()")
        pg.wait_for_timeout(400)
        g = pg.evaluate("() => ({set:document.querySelector('#rs1Set').textContent, vd:document.querySelector('#rs1Vd').textContent})")
        ok("합격 프리셋", g)
        if g["set"] != "40,000" or g["vd"] != "충족":
            bad("합격 프리셋", g)

        st1 = pg.evaluate("""() => ({txt:document.querySelector('#rs1Play').textContent.trim(),
            on:document.querySelector('#rs1Play').classList.contains('on'), press:document.querySelector('#rs1Play').getAttribute('aria-pressed')})""")
        pg.evaluate("() => document.querySelector('#rs1Play').click()")
        pg.wait_for_timeout(400)
        st2 = pg.evaluate("""() => ({txt:document.querySelector('#rs1Play').textContent.trim(),
            on:document.querySelector('#rs1Play').classList.contains('on'), press:document.querySelector('#rs1Play').getAttribute('aria-pressed')})""")
        pg.evaluate("() => document.querySelector('#rs1Play').click()")
        pg.wait_for_timeout(300)
        st3 = pg.evaluate("""() => ({txt:document.querySelector('#rs1Play').textContent.trim(),
            on:document.querySelector('#rs1Play').classList.contains('on')})""")
        ok("재생 토글", json.dumps([st1, st2, st3], ensure_ascii=False))
        if not (st1["on"] != st2["on"] and st1["on"] == st3["on"]):
            bad("재생/일시정지 토글이 동작하지 않음", [st1, st2, st3])

        sfx0 = pg.evaluate("() => document.querySelector('#rs1Sfx').getAttribute('aria-pressed')")
        pg.evaluate("() => document.querySelector('#rs1Sfx').click()")
        pg.wait_for_timeout(200)
        sfx1 = pg.evaluate("() => ({p:document.querySelector('#rs1Sfx').getAttribute('aria-pressed'), cls:document.querySelector('#rs1Sfx').className, snd:document.querySelector('#rs1Snd').textContent})")
        pg.evaluate("() => document.querySelector('#rs1Sfx').click()")
        pg.wait_for_timeout(200)
        sfx2 = pg.evaluate("() => document.querySelector('#rs1Sfx').getAttribute('aria-pressed')")
        ok("효과음 토글", f"{sfx0} → {json.dumps(sfx1, ensure_ascii=False)} → {sfx2}")
        if not (sfx0 == "true" and sfx1["p"] == "false" and sfx2 == "true"):
            bad("효과음 토글", [sfx0, sfx1, sfx2])
        if sfx1.get("snd") != "🔇":
            bad("사운드 버튼 아이콘 동기화", sfx1)

        pg.evaluate("() => document.querySelector('#rs1Reset').click()")
        pg.wait_for_timeout(300)
        r = pg.evaluate("() => ({set:document.querySelector('#rs1Set').textContent, area:document.querySelector('#rs1Av').textContent, mode:document.querySelector('#rs1 [data-r1c=\"in\"]').classList.contains('on')})")
        ok("초기화", r)
        if not (r["set"] == "40,000" and r["area"] == "400" and r["mode"]):
            bad("초기화가 400/40,000으로 돌아오지 않음", r)

        print("[4] rs2 — 최원단·유입구")
        far1 = pg.evaluate("() => document.querySelector('#rs2Far').textContent")
        pg.evaluate("() => document.querySelector('#rs2 [data-r2n=\"2\"]').click()")
        pg.wait_for_timeout(350)
        far2 = pg.evaluate("() => ({far:document.querySelector('#rs2Far').textContent, chip:document.querySelector('#rs2ChipA').textContent, e3:document.querySelector('#rs2E3').textContent})")
        pg.evaluate("() => document.querySelector('#rs2 [data-r2n=\"4\"]').click()")
        pg.wait_for_timeout(350)
        far4 = pg.evaluate("() => ({far:document.querySelector('#rs2Far').textContent, chip:document.querySelector('#rs2ChipA').textContent, e1:document.querySelector('#rs2E1').textContent})")
        ok("배출구 1/2/4", f"{far1} / {json.dumps(far2, ensure_ascii=False)} / {json.dumps(far4, ensure_ascii=False)}")
        if far1 != "14.1" or far2["far"] != "11.2" or far4["far"] != "7.1":
            bad("최원단 값", [far1, far2["far"], far4["far"]])
        if "❌" not in far2["chip"] or "✅" not in far4["chip"]:
            bad("2개 미달·4개 충족 칩", [far2["chip"], far4["chip"]])

        set_range(pg, "#rs2Hr", 2.6)
        h26 = pg.evaluate("() => ({chip:document.querySelector('#rs2ChipB').textContent, h:document.querySelector('#rs2H').textContent})")
        set_range(pg, "#rs2Hr", 1.2)
        set_range(pg, "#rs2Vr", 7)
        v7 = pg.evaluate("() => document.querySelector('#rs2ChipC').textContent")
        pg.evaluate("() => document.querySelector('#rs2Floor').click()")
        pg.wait_for_timeout(300)
        vfl = pg.evaluate("() => ({chip:document.querySelector('#rs2ChipC').textContent, label:document.querySelector('#rs2Floor').textContent.trim()})")
        pg.evaluate("() => document.querySelector('#rs2Floor').click()")
        set_range(pg, "#rs2Vr", 3)
        ok("유입구 2.6 m", json.dumps(h26, ensure_ascii=False))
        if "❌" not in h26["chip"]:
            bad("2.6 m가 미달로 나오지 않음", h26)
        ok("풍속 7 ㎧ / 바닥분출 1 ㎧", v7 + " · " + json.dumps(vfl, ensure_ascii=False))
        if "❌" not in v7 or "❌" not in vfl["chip"] or "1 ㎧" not in vfl["chip"]:
            bad("풍속 상한 판정", [v7, vfl])

        pg.evaluate("() => document.querySelector('#rs1Bad')")
        pg.evaluate("() => document.querySelector('#rs2Bad').click()")
        pg.wait_for_timeout(400)
        badp = pg.evaluate("() => ({h:document.querySelector('#rs2H').textContent, v:document.querySelector('#rs2V').textContent, far:document.querySelector('#rs2Far').textContent, sub:document.querySelector('#rs2Stg').textContent})")
        pg.evaluate("() => document.querySelector('#rs2Good').click()")
        pg.wait_for_timeout(400)
        goodp = pg.evaluate("() => ({h:document.querySelector('#rs2H').textContent, v:document.querySelector('#rs2V').textContent, far:document.querySelector('#rs2Far').textContent, chip:[...document.querySelectorAll('#rs2 .pw-chip')].map(c=>c.textContent.trim())})")
        ok("rs2 프리셋", json.dumps(badp, ensure_ascii=False)[:150])
        ok("rs2 합격", json.dumps(goodp, ensure_ascii=False)[:220])
        if not (goodp["h"] == "1.2" and goodp["v"] == "3.0" and goodp["far"] == "7.1"):
            bad("rs2 합격 프리셋", goodp)
        pg.evaluate("() => document.querySelector('#rs2Reset').click()")
        pg.wait_for_timeout(300)
        rs2r = pg.evaluate("() => ({far:document.querySelector('#rs2Far').textContent, h:document.querySelector('#rs2H').textContent})")
        if rs2r["far"] != "14.1" or rs2r["h"] != "1.2":
            bad("rs2 초기화", rs2r)
        else:
            ok("rs2 초기화", rs2r)

        print("[5] 낭독 멈춤")
        cnt = pg.evaluate("""() => document.querySelectorAll('#rs2Voice ~ [data-fx-say-stop], #rs1Voice ~ [data-fx-say-stop]').length""")
        ok("멈춤 버튼 수", cnt)
        if cnt < 2:
            bad("낭독 멈춤 버튼 누락", cnt)
        pg.evaluate("() => document.querySelector('#rs1Voice ~ [data-fx-say-stop]').click()")
        pg.wait_for_timeout(200)
        off = pg.evaluate("() => document.querySelector('#rs1Voice').classList.contains('on')")
        if off:
            bad("낭독 멈춤 후에도 내레이션 토글 켜짐")
        else:
            ok("낭독 멈춤 → 내레이션 off")

        print("[6] 세부 조건 접힘 상태")
        fold = pg.evaluate("""() => [...document.querySelectorAll('#rs1 .rs-adv, #rs2 .rs-adv')].map(d => d.open)""")
        ok("세부 조건 기본 접힘", fold)
        if any(fold):
            bad("세부 조건이 기본으로 펼쳐져 있음", fold)
        pg.evaluate("() => document.querySelector('#rs1 .rs-adv').querySelector('summary').click()")
        pg.wait_for_timeout(250)
        opened = pg.evaluate("() => document.querySelector('#rs1 .rs-adv').open")
        ok("세부 조건 열기", opened)
        if not opened:
            bad("세부 조건이 열리지 않음")

        print("[7] 한 화면 배치 (400 px)")
        box = pg.evaluate("""() => { const el=document.querySelector('#rs1');
            const cv=el.querySelector('canvas').getBoundingClientRect();
            const tiles=el.querySelector('.pw-grid').getBoundingClientRect();
            const chips=el.querySelector('.pw-verdict').getBoundingClientRect();
            const ctl=el.querySelector('.rs-ctl').getBoundingClientRect();
            return {cv:Math.round(cv.top), cvh:Math.round(cv.height), tiles:Math.round(tiles.bottom), chips:Math.round(chips.bottom), ctl:Math.round(ctl.top), vh:window.innerHeight};}""")
        ok("rs1 배치", json.dumps(box))
        span = box["chips"] - box["cv"]
        if span > box["vh"] - 120:
            bad("캔버스+수치+판정이 한 화면을 넘음", span)

        print("[8] 캡처")
        pg.evaluate("() => document.querySelectorAll('details.rs-adv').forEach(d => d.open = false)")
        pg.evaluate("""() => { const b=document.getElementById('fxUpdBanner'); if(b) b.remove();
            document.querySelectorAll('.pagenav,.topbar,.rt-toggle').forEach(e=>e.remove()); }""")
        pg.set_viewport_size({"width": 400, "height": 1000})
        for rid, name in (("rs1", "study-1213-hmi-rs1-400-dark.png"), ("rs2", "study-1213-hmi-rs2-400-dark.png")):
            pg.evaluate("(id) => { const el=document.getElementById(id);"
                        " const sec=el.closest('.ch-sec'); if(sec) sec.style.contentVisibility='visible';"
                        " el.scrollIntoView({block:'start'}); }", rid)
            pg.wait_for_timeout(1400)
            pg.screenshot(path=os.path.join(OUT, name))
            ok("캡처", name)
        ctx.close()

        # 900 px 라이트
        c2 = browser.new_context(viewport={"width": 900, "height": 1200}, device_scale_factor=2)
        c2.add_init_script(AUTH % (ROUND, "light"))
        p2 = c2.new_page()
        p2.on("pageerror", lambda e: errors.append("900/light: " + str(e)[:200]))
        p2.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
        p2.wait_for_timeout(2600)
        p2.evaluate("""() => { const b=document.getElementById('fxUpdBanner'); if(b) b.remove();
            document.querySelectorAll('.pagenav,.topbar,.rt-toggle').forEach(e=>e.remove()); }""")
        p2.evaluate("""() => { const el=document.getElementById('rs1');
            const sec=el.closest('.ch-sec'); if(sec) sec.style.contentVisibility='visible';
            el.scrollIntoView({block:'start'}); }""")
        p2.wait_for_timeout(1400)
        p2.screenshot(path=os.path.join(OUT, "study-1213-hmi-900-light.png"))
        ok("캡처", "study-1213-hmi-900-light.png")
        c2.close()

        print("[9] 가로 넘침 · 오류")
        for w, h in [(400, 900), (760, 1000), (1120, 800)]:
            for theme in ("light", "dark"):
                c = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                c.add_init_script(AUTH % (ROUND, theme))
                page = c.new_page()
                page.on("pageerror", lambda e, tag=f"{w}/{theme}": errors.append(tag + ": " + str(e)[:200]))
                page.on("console", lambda m, tag=f"{w}/{theme}": errors.append(tag + " console:" + m.text[:150])
                        if (m.type == "error" and "Failed to load resource" not in m.text) else None)
                page.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
                page.wait_for_timeout(2400)
                m = page.evaluate("""() => { const over=[...document.querySelectorAll('.round-panel:not([hidden]) *')]
                    .filter(el => el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX === 'visible')
                    .slice(0,5).map(el => (el.className||el.tagName)+':'+el.scrollWidth+'>'+el.clientWidth);
                  const cv=[...document.querySelectorAll('#rs1Cv,#rs2Cv')].map(c=>{const r=c.getBoundingClientRect();return Math.round(r.width)+'x'+Math.round(r.height);});
                  return {doc: document.documentElement.scrollWidth - document.documentElement.clientWidth, over, cv};}""")
                ok(f"{w}/{theme}", f"doc {m['doc']} · 넘친 요소 {len(m['over'])} {m['over'][:2]} · 캔버스 {m['cv']}")
                if m["doc"] > 0 or m["over"]:
                    bad(f"{w}/{theme} 가로 넘침", json.dumps(m, ensure_ascii=False)[:300])
                c.close()
        browser.close()
    httpd.shutdown()
    print("\n[10] 페이지/콘솔 오류", len(errors))
    for e in errors[:8]:
        print("   ", e)
    print("\n결과:", "PASS" if not fails and not errors else "FAIL", "· ok", len(oks), "· fail", len(fails))
    raise SystemExit(0 if not fails and not errors else 1)


if __name__ == "__main__":
    main()
