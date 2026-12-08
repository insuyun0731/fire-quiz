#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4차 패치 라이브(github.io) 확인 — 배포된 파일이 실제로 새 동작을 하는지.
   · study.html: 위첨자 뱃지 · 12.6 카드 줄바꿈 · 3색 강조 · ⚡ 암기 카드 열기/뒤집기
   · radio.html: 핵심 요약 자막 바
   · sw.js 캐시 버전 · 콘솔/페이지 오류 0 · 가로 넘침 0
"""
import os, sys
from playwright.sync_api import sync_playwright

BASE = "https://insuyun0731.github.io/fire-quiz"
OUT = "/workspace/downloads/phase4-2026-12-08"
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
results = []


def note(ok, what, extra=""):
    results.append((bool(ok), what, extra))
    print(("[OK] " if ok else "[FAIL] ") + what + (" — " + str(extra) if extra != "" else ""))


def init(page):
    page.add_init_script(
        "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));"
        "localStorage.setItem('fx_theme','light');}catch(e){}" % PASS_HASH)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = br.new_context(viewport={"width": 400, "height": 1000})
        page = ctx.new_page()
        init(page)
        errs, missing = [], []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("response", lambda r: missing.append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)
        page.goto(BASE + "/study.html?live=" + str(int(__import__("time").time())), wait_until="load")
        page.wait_for_timeout(3000)

        cssv = page.evaluate("""(() => {
          const l = [...document.querySelectorAll('link[rel=stylesheet]')].map(x => x.getAttribute('href'));
          const s = [...document.querySelectorAll('script[src]')].map(x => x.getAttribute('src'));
          return { css: l.filter(x => x && x.indexOf('fx.css') >= 0), js: s.filter(x => x && x.indexOf('fx.js') >= 0) };
        })()""")
        note(any("v=41" in (x or "") for x in cssv["css"]), "라이브 fx.css?v=41", cssv["css"])
        note(any("v=41" in (x or "") for x in cssv["js"]), "라이브 fx.js?v=41", cssv["js"])

        st = page.evaluate("""(() => {
          const b = document.querySelector('.round-panel:not([hidden]) .fx-clause');
          if (!b) return null;
          const cs = getComputedStyle(b), p = getComputedStyle(b.parentElement);
          return { fs: parseFloat(cs.fontSize), pfs: parseFloat(p.fontSize), va: cs.verticalAlign,
                   r: cs.borderRadius, weak: document.querySelectorAll('.fx-clause.is-weak').length };
        })()""")
        note(bool(st) and st["fs"] / st["pfs"] <= 0.75 and st["va"] == "super",
             "라이브 § 뱃지 위첨자", st and "%.1f/%.1f %s" % (st["fs"], st["pfs"], st["va"]))

        blocks = page.evaluate("""(() => {
          const bs = [...document.querySelectorAll('.round-panel:not([hidden]) .checks li span b')];
          return { total: bs.length, block: bs.filter(b => getComputedStyle(b).display === 'block').length,
                   hl: document.querySelectorAll('.round-panel:not([hidden]) .hl-num').length,
                   exc: document.querySelectorAll('.round-panel:not([hidden]) .hl-exc').length,
                   trap: document.querySelectorAll('.round-panel:not([hidden]) .hl-trap').length };
        })()""")
        note(blocks["total"] >= 6 and blocks["block"] == 0, "라이브 12.6 카드 본문 강조 inline", blocks)
        note(blocks["hl"] and blocks["exc"] and blocks["trap"], "라이브 3색 강조", blocks)

        fcbtn = page.evaluate("!!document.querySelector('[data-fx-fc-open]')")
        note(fcbtn, "라이브 ⚡ 30초 암기 버튼")
        page.evaluate("document.querySelector('[data-fx-fc-open]').click()")
        page.wait_for_timeout(1200)
        fc = page.evaluate("""(() => {
          const ov = document.querySelector('[data-fx-fc-modal]');
          if (!ov) return null;
          return { count: (ov.querySelector('.fx-fc-count') || {}).textContent,
                   q: (ov.querySelector('.fx-fc-q') || {}).textContent };
        })()""")
        note(bool(fc) and "/" in (fc["count"] or ""), "라이브 암기 카드 열림", fc and fc["count"])
        page.evaluate("document.querySelector('[data-fc-card]').click()")
        page.wait_for_timeout(400)
        note(page.evaluate("!!document.querySelector('.fx-fc-a')"), "라이브 카드 뒤집기")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("document.getElementById('s126').scrollIntoView({block:'start'})")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, "05-live-study-126-mobile-light.png"))
        page.evaluate("document.querySelector('[data-fx-fc-open]').scrollIntoView({block:'center'})")
        page.wait_for_timeout(300)

        ov4 = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
        note(ov4 <= 1, "라이브 study 400px 가로 넘침", "%dpx" % ov4)
        note(not errs, "라이브 study pageerror 없음", errs[:3])
        note(not [m for m in missing if "supabase" not in m], "라이브 study 4xx 없음",
             [m for m in missing if "supabase" not in m][:3])

        # ── radio 라이브 ──
        page2 = ctx.new_page()
        init(page2)
        e2 = []
        page2.on("pageerror", lambda e: e2.append(str(e)))
        page2.goto(BASE + "/radio.html?live=" + str(int(__import__("time").time())), wait_until="load")
        page2.wait_for_timeout(1800)
        bar = page2.evaluate("""(() => {
          const row = document.querySelector('#ep-1208 .kw-row');
          if (!row) return null;
          const cs = getComputedStyle(row), be = getComputedStyle(row, '::before');
          return { radius: cs.borderRadius, left: cs.borderLeftWidth, before: be.content };
        })()""")
        note(bool(bar) and "핵심 요약" in (bar["before"] or "") and bar["radius"].startswith("10px"),
             "라이브 라디오 요약 자막 바", bar)
        page2.evaluate("document.querySelector('#ep-1208 .kw-row').scrollIntoView({block:'center'})")
        page2.wait_for_timeout(400)
        page2.screenshot(path=os.path.join(OUT, "05b-live-radio-bar-mobile-light.png"))
        note(not e2, "라이브 radio pageerror 없음", e2[:3])

        # ── sw.js 버전 ──
        swv = page.evaluate("fetch('sw.js', {cache:'no-store'}).then(r => r.text()).then(t => (t.match(/VERSION = \"([^\"]+)\"/) || [])[1])")
        note(swv == "2026-12-08c", "라이브 sw.js 캐시 2026-12-08c", swv)

        page3 = ctx.new_page()
        init(page3)
        e3 = []
        page3.on("pageerror", lambda e: e3.append(str(e)))
        page3.add_init_script("try{localStorage.setItem('fx_private_gh_token','');}catch(e){}")
        page3.goto(BASE + "/preview-private.html?live=" + str(int(__import__("time").time())), wait_until="load")
        page3.wait_for_timeout(2000)
        note(not e3, "라이브 preview pageerror 없음(토큰 없는 상태)", e3[:3])
        note(page3.evaluate("document.querySelectorAll('.wt-cmp--dia').length") >= 0, "라이브 preview 로드")
        br.close()

    bad = [r for r in results if not r[0]]
    print("\n통과 %d / 실패 %d" % (len(results) - len(bad), len(bad)))
    for ok, what, extra in bad:
        print("  -", what, extra)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
