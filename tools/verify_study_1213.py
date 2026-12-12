#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-13 제17장 거실 제연설비(NFTC 501) 교안 게시 검증 (로컬 서버 + Playwright).
    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_study_1213.py"""
import json, os, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8814
ROUND = "2026-12-13"
fails, oks = [], []
def ok(m, e=""): oks.append(m); print("  OK  " + m + ((" — " + str(e)) if e != "" else ""))
def bad(m, e=""): fails.append(m); print("  ✗   " + m + ((" — " + str(e)) if e != "" else ""))
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve():
    h = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start(); time.sleep(0.3); return h
AUTH = ('try{localStorage.setItem("fxAuth.v1",JSON.stringify({v:1,h:"'
        'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"'
        ',exp:Date.now()+86400000}));localStorage.setItem("fire_study_round_v1","%s");'
        'localStorage.setItem("fx_theme","%s");}catch(e){}')


def set_range(pg, sel, val):
    pg.evaluate("""([s,v]) => { const el=document.querySelector(s); if(!el) return;
      el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true}));}""", [sel, val])
    pg.wait_for_timeout(200)

def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True); httpd = serve(); errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
        ctx.add_init_script(AUTH % (ROUND, "dark"))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("400/dark: " + str(e)[:300]))
        pg.on("console", lambda m: errors.append("console:" + m.text[:200]) if (m.type == "error" and "supabase" not in m.text and "Failed to load resource" not in m.text) else None)
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2800)

        print("[1] 로드");  ok("문서 제목", pg.title())
        cur = pg.evaluate("() => document.querySelector('.round-panel:not([hidden])').dataset.roundId")
        (ok if cur == ROUND else bad)("열린 회차", cur)

        print("[2] 상단 탭 라벨")
        nav = pg.evaluate("""() => [...document.querySelectorAll('.nav-badge')]
            .map(a => ({t: a.textContent.replace(/\\s+/g,' ').trim(), y: a.getBoundingClientRect().top|0, w: a.getBoundingClientRect().width|0}))
            .filter(a => a.w > 0 && a.y >= 0)""")
        labels = [n["t"] for n in nav]; rows = len(set(n["y"] for n in nav))
        ok("탭", " | ".join(labels)[:200]); ok("탭 줄 수", rows)
        if rows != 2: bad("상단 탭이 2줄이 아님", [n["y"] for n in nav])
        for n in ["⏱️ 공부시간", "📚 오늘의 공부", "🎧 라디오"]:
            if not any(x.startswith(n) for x in labels): bad("탭 없음 " + n, labels)

        print("[3] 회차 칩")
        chips = pg.evaluate("""() => [...document.querySelectorAll('#roundChips .round-chip')].slice(0,3)
            .map(c => c.dataset.round + (c.classList.contains('active')?'*':''))""")
        ok("칩", chips)
        if not (chips and chips[0].startswith(ROUND + "*")): bad("첫 칩이 12-13 활성 아님", chips)

        print("[4] 시뮬레이터 ② (rs2) — 좌표·최원단")
        base = pg.evaluate("""() => ({far:(document.querySelector('#rs2Far')||{}).textContent,
            tag:(document.querySelector('#rs2Tag')||{}).textContent,
            chips:[...document.querySelectorAll('#rs2 .pw-chip')].map(c=>c.textContent.trim())})""")
        ok("1개", json.dumps(base, ensure_ascii=False)[:200])
        if base["far"] != "14.1": bad("1개 최원단", base["far"])
        pg.evaluate("() => document.querySelector('#rs2 [data-r2n=\"2\"]').click()"); pg.wait_for_timeout(400)
        two = pg.evaluate("""() => ({far:(document.querySelector('#rs2Far')||{}).textContent,
            mid:(document.querySelector('#rs2E3')||{}).textContent,
            chip:(document.querySelector('#rs2ChipA')||{}).textContent})""")
        ok("2개", json.dumps(two, ensure_ascii=False)[:220])
        if two["far"] != "11.2" or "11.2" not in two["mid"] or "✅" in two["chip"]: bad("2개가 미달로 나오지 않음", two)
        pg.evaluate("() => document.querySelector('#rs2 [data-r2n=\"4\"]').click()"); pg.wait_for_timeout(400)
        four = pg.evaluate("""() => ({far:(document.querySelector('#rs2Far')||{}).textContent,
            mid:(document.querySelector('#rs2E3')||{}).textContent, e1:(document.querySelector('#rs2E1')||{}).textContent,
            chip:(document.querySelector('#rs2ChipA')||{}).textContent,
            stg:(document.querySelector('#rs2Stg')||{}).textContent})""")
        ok("4개", json.dumps(four, ensure_ascii=False)[:260])
        if four["far"] != "7.1" or "✅" not in four["chip"] or "(5, 5)" not in four["e1"]: bad("4개 배치가 충족으로 나오지 않음", four)
        pg.evaluate("() => document.querySelector('#rs2Good').click()"); pg.wait_for_timeout(400)
        good = pg.evaluate("() => (document.querySelector('#rs2Far')||{}).textContent")
        ok("합격 버튼", good)
        if good != "7.1": bad("합격 버튼이 4개 배치가 아님", good)
        set_range(pg, "#rs2Hr", 2.6)
        short = pg.evaluate("() => (document.querySelector('#rs2ChipB')||{}).textContent")
        ok("유입 2.6 m", short)
        if "✅" in short: bad("유입 2.6 m가 통과로 나옴", short)
        pg.evaluate("() => document.querySelector('#rs2Reset').click()"); pg.wait_for_timeout(400)

        print("[5] 시뮬레이터 ① (rs1)")
        b1 = pg.evaluate("() => (document.querySelector('#rs1Req')||{}).textContent")
        set_range(pg, "#rs1Ar", 300)
        a1 = pg.evaluate("() => ({req:(document.querySelector('#rs1Req')||{}).textContent, area:(document.querySelector('#rs1Av')||{}).textContent})")
        ok("rs1 조작", json.dumps({"before": b1, "after": a1}, ensure_ascii=False)[:200])
        if json.dumps(b1) == json.dumps(a1["req"]): bad("rs1 이 슬라이더에 반응하지 않음", a1)
        pg.evaluate("() => document.querySelector('#rs1Reset').click()"); pg.wait_for_timeout(300)

        print("[6] 낭독 멈춤 버튼")
        n = pg.evaluate("""() => document.querySelectorAll('#rs2Voice ~ [data-fx-say-stop], #rs1Voice ~ [data-fx-say-stop]').length""")
        ok("멈춤 버튼 수", n)
        if n < 2: bad("낭독 멈춤 버튼이 두 시뮬레이터에 없음", n)
        pg.evaluate("() => document.querySelector('#rs2Voice ~ [data-fx-say-stop]').click()"); pg.wait_for_timeout(200)
        off = pg.evaluate("() => document.querySelector('#rs2Voice').classList.contains('on')")
        ok("멈춤 후 내레이션 off", off)
        if off: bad("멈춤 눌러도 내레이션 토글이 켜져 있음")

        print("[7] 검수표 모달")
        P = f'.round-panel[data-round-id="{ROUND}"]'
        btn = pg.locator(f"{P} [data-inspection-btn]")
        ok("버튼 개수", btn.count())
        pg.evaluate("""() => document.querySelector(%r + ' [data-inspection-btn]').scrollIntoView({block:'center'})""" % P)
        pg.wait_for_timeout(700)
        pg.evaluate("() => document.querySelector(%r + ' [data-inspection-btn]').click()" % P)
        pg.wait_for_timeout(500)
        modal = pg.evaluate("""() => { const w=document.querySelector('.fx-inspect-modal');
          return {open:!!w, title:(document.querySelector('.fx-inspect-title')||{}).textContent||'',
                  rows:document.querySelectorAll('.fx-inspect-table tbody tr').length};}""")
        ok("모달", json.dumps(modal, ensure_ascii=False)[:200])
        if not modal["open"] or modal["rows"] < 15 or "2026-12-13" not in modal["title"]:
            bad("검수표 모달(12-13 데이터)", modal)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        ok("중복 id #inspectionReportMount", pg.evaluate("() => document.querySelectorAll('#inspectionReportMount').length"))

        print("[8] 캡처")
        pg.evaluate("""() => { const b=document.getElementById('fxUpdBanner'); if(b) b.remove();
            const tb=document.querySelector('.topbar'); if(tb) tb.style.position='static'; }""")
        pg.evaluate("() => window.scrollTo(0,0)"); pg.wait_for_timeout(300)
        pg.set_viewport_size({"width": 400, "height": 1500}); pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(OUT, "study-1213-400-dark.png")); ok("캡처 1", "downloads/study-1213-400-dark.png")
        pg.set_viewport_size({"width": 400, "height": 1000})
        pg.evaluate("() => document.querySelector('#rs2Good').click()"); pg.wait_for_timeout(500)
        pg.evaluate("() => document.querySelectorAll('.pagenav,.topbar,#fxUpdBanner,.rt-toggle').forEach(e=>e.remove())")
        pg.wait_for_timeout(200)
        pg.evaluate("""() => { const el=document.querySelector('#rs2');
            const sec = el.closest('.ch-sec'); if (sec) sec.style.contentVisibility = 'visible';
            el.scrollIntoView({block:'start'}); }""")
        pg.wait_for_timeout(900)
        ok("캡처 2 위치", json.dumps(pg.evaluate("""() => { const r=document.querySelector('#rs2').getBoundingClientRect();
            return {top:r.top|0,h:r.height|0,w:r.width|0, far:(document.querySelector('#rs2Far')||{}).textContent};}""")))
        pg.screenshot(path=os.path.join(OUT, "study-1213-sim-400-dark.png")); ok("캡처 2", "downloads/study-1213-sim-400-dark.png")
        ctx.close()

        print("[9] 가로 넘침 · 오류")
        for w, h in [(400, 900), (760, 1000), (1120, 800)]:
            for theme in ("light", "dark"):
                c = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                c.add_init_script(AUTH % (ROUND, theme))
                page = c.new_page()
                page.on("pageerror", lambda e, tag=f"{w}/{theme}": errors.append(tag + ": " + str(e)[:200]))
                page.on("console", lambda m, tag=f"{w}/{theme}": errors.append(tag + " console:" + m.text[:150]) if (m.type == "error" and "Failed to load resource" not in m.text) else None)
                page.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
                page.wait_for_timeout(2500)
                m = page.evaluate("""() => { const over=[...document.querySelectorAll('.round-panel:not([hidden]) *')]
                    .filter(el => el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX === 'visible')
                    .slice(0,5).map(el => (el.className||el.tagName)+':'+el.scrollWidth+'>'+el.clientWidth);
                  return {doc: document.documentElement.scrollWidth - document.documentElement.clientWidth, over};}""")
                ok(f"{w}/{theme}", f"doc {m['doc']} · 넘친 요소 {len(m['over'])} {m['over'][:2]}")
                if m["doc"] > 0 or m["over"]: bad(f"{w}/{theme} 가로 넘침", json.dumps(m, ensure_ascii=False)[:300])
                c.close()
        browser.close()
    httpd.shutdown()
    print("\n[10] 페이지/콘솔 오류", len(errors))
    for e in errors[:6]: print("   ", e)
    print("\n결과:", "PASS" if not fails and not errors else "FAIL", "· ok", len(oks), "· fail", len(fails))
    raise SystemExit(0 if not fails and not errors else 1)

if __name__ == "__main__":
    main()
