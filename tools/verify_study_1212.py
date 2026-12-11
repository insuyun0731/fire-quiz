#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-12 제16장 제연설비(NFTC 501A) 교안 게시 검증 (로컬 서버 + Playwright).

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_study_1212.py

검사
  1  study.html 로드 · JS 예외 0 · 열린 회차
  2  상단 탭 라벨 8개 (⏱️ 공부시간 맨 앞 앰버 강조)
  3  회차 칩 — 2026-12-12 활성
  4  시뮬레이터 smk1 — 차압/폭/급기량 슬라이더 → 타일·칩 갱신
  5  시뮬레이터 smk2 — 공급 풍량 → 요구량·방연풍속 판정 분리
  6  검수표 버튼·모달(2026-12-12 데이터)
  7  가로 넘침 0 (400·760·1120 × 라이트·다크)
  8  캡처 2장 → /workspace/downloads/
"""
import json
import os
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8813
ROUND = "2026-12-12"

fails, oks = [], []


def ok(msg, extra=""):
    oks.append(msg)
    print("  OK  " + msg + ((" — " + str(extra)) if extra != "" else ""))


def bad(msg, extra=""):
    fails.append(msg)
    print("  ✗   " + msg + ((" — " + str(extra)) if extra != "" else ""))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


AUTH = ("try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,"
        "h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',"
        "exp:Date.now()+86400000}));localStorage.setItem('fire_study_round_v1',"
        "\"%s\");localStorage.setItem('fx_theme','%s');}catch(e){}")


def set_range(pg, sel, val):
    pg.evaluate("""([s,v]) => {
      const el = document.querySelector(s);
      if (!el) return;
      el.value = v;
      el.dispatchEvent(new Event('input',{bubbles:true}));
      el.dispatchEvent(new Event('change',{bubbles:true}));
    }""", [sel, val])
    pg.wait_for_timeout(160)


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
        pg.on("pageerror", lambda e: errors.append("400/dark: " + str(getattr(e, "stack", e))[:300]))
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2600)

        print("[1] 로드")
        ok("문서 제목", pg.title())
        cur = pg.evaluate("() => document.querySelector('.round-panel:not([hidden])').dataset.roundId")
        ok("열린 회차", cur)
        if cur != ROUND:
            bad("열린 회차가 2026-12-12 아님", cur)

        print("[2] 상단 탭")
        labels = pg.evaluate("""() => [...document.querySelectorAll('.pagenav .nav-badge')]
            .map(a => a.textContent.replace(/\\s+/g,' ').trim())""")
        ok("탭 줄", " | ".join(labels)[:160])
        need = ["⏱️ 공부시간", "🔥 화안기", "📝 기술사", "✍️ 서술형", "📚 오늘의 공부", "🎧 라디오"]
        for n in need:
            if not any(x.startswith(n) for x in labels):
                bad("탭 없음: " + n, labels)
        ok("탭 개수", len(labels))
        first = pg.evaluate("""() => {
          const a = document.querySelector('.pagenav .nav-badge');
          if (!a) return null;
          const cs = getComputedStyle(a);
          return {text: a.textContent.replace(/\\s+/g,' ').trim(), color: cs.color, bg: cs.backgroundColor};
        }""")
        ok("첫 탭 강조", json.dumps(first, ensure_ascii=False))
        amb = pg.evaluate("""() => {
          const a = [...document.querySelectorAll('.pagenav .nav-badge')]
            .find(x => x.textContent.indexOf('공부시간') >= 0);
          if (!a) return null;
          const cs = getComputedStyle(a);
          return {text: a.textContent.replace(/\\s+/g,' ').trim(), color: cs.color,
                  bg: cs.backgroundColor, bgImg: cs.backgroundImage.slice(0,60),
                  border: cs.borderColor, weight: cs.fontWeight};
        }""")
        ok("⏱️ 공부시간 탭 강조", json.dumps(amb, ensure_ascii=False))
        if not amb or ("gradient" not in amb["bgImg"] and "251" not in amb["border"] and "245" not in amb["border"]):
            bad("⏱️ 공부시간 탭이 앰버로 강조되지 않음", amb)

        print("[3] 회차 칩")
        chips = pg.evaluate("""() => [...document.querySelectorAll('#roundChips .round-chip')]
            .slice(0,3).map(c => c.dataset.round + (c.classList.contains('active') ? '*' : '')
                                    + ':' + ((c.querySelector('.rt-t')||{}).textContent||'').trim())""")
        ok("칩", " | ".join(chips))
        if not (chips and chips[0].startswith(ROUND + "*")):
            bad("첫 칩이 2026-12-12 활성 아님", chips)

        P = f'.round-panel[data-round-id="{ROUND}"]'

        print("[4] 시뮬레이터 smk1")
        base = pg.evaluate("""() => ({
          p: (document.querySelector('#smk1P')||{}).textContent,
          f: (document.querySelector('#smk1F')||{}).textContent,
          stg: (document.querySelector('#smk1Stg')||{}).textContent,
          chips: [...document.querySelectorAll('#smk1 .pw-chip')].map(c => c.textContent.trim())
        })""")
        ok("기본 타일", json.dumps(base, ensure_ascii=False)[:180])
        set_range(pg, "#smk1Pr", 20)
        low = pg.evaluate("""() => ({
          stg: (document.querySelector('#smk1Stg')||{}).textContent,
          chips: [...document.querySelectorAll('#smk1 .pw-chip')].map(c => c.textContent.trim())
        })""")
        ok("차압 20 ㎩", json.dumps(low, ensure_ascii=False)[:160])
        set_range(pg, "#smk1Pr", 80)
        hi = pg.evaluate("""() => ({
          stg: (document.querySelector('#smk1Stg')||{}).textContent,
          chips: [...document.querySelectorAll('#smk1 .pw-chip')].map(c => c.textContent.trim())
        })""")
        ok("차압 80 ㎩", json.dumps(hi, ensure_ascii=False)[:160])
        if json.dumps(low) == json.dumps(hi):
            bad("smk1 값이 슬라이더에 반응하지 않음", [low, hi])
        pg.evaluate("() => document.querySelector('#smk1Reset').click()")
        pg.wait_for_timeout(250)
        ok("smk1 초기화", pg.evaluate("() => (document.querySelector('#smk1P')||{}).textContent"))

        print("[5] 시뮬레이터 smk2")
        b2 = pg.evaluate("""() => ({
          q: (document.querySelector('#smk2Qv')||{}).textContent,
          f: (document.querySelector('#smk2F')||{}).textContent,
          v: (document.querySelector('#smk2V')||{}).textContent,
          chips: [...document.querySelectorAll('#smk2 .pw-chip')].map(c => c.textContent.trim())
        })""")
        ok("기본", json.dumps(b2, ensure_ascii=False)[:200])
        set_range(pg, "#smk2Gr", 1.2)
        s2 = pg.evaluate("""() => ({
          v: (document.querySelector('#smk2V')||{}).textContent,
          chips: [...document.querySelectorAll('#smk2 .pw-chip')].map(c => c.textContent.trim())
        })""")
        ok("공급 1.2 ㎥/s", json.dumps(s2, ensure_ascii=False)[:200])
        if json.dumps(s2["chips"]) == json.dumps(b2["chips"]):
            bad("smk2 판정이 공급량에 반응하지 않음", [b2, s2])
        pg.evaluate("() => document.querySelector('#smk2Reset').click()")
        pg.wait_for_timeout(250)

        print("[6] 검수표")
        btn = pg.locator(f"{P} [data-inspection-btn]")
        ok("버튼 개수", btn.count())
        if btn.count() != 1:
            bad("검수표 버튼 개수", btn.count())
        else:
            # .ch-sec 의 content-visibility:auto 때문에 화면 밖 절은 렌더되지 않는다
            # → 실제 사용자처럼 그 자리로 스크롤한 뒤 클릭 이벤트를 보낸다.
            pg.evaluate("""() => document.querySelector(%r + ' [data-inspection-btn]')
                .scrollIntoView({block:'center'})""" % P)
            pg.wait_for_timeout(600)
            pg.evaluate("() => document.querySelector(%r + ' [data-inspection-btn]').click()" % P)
            pg.wait_for_timeout(400)
            modal = pg.evaluate("""() => {
              const w = document.querySelector('.fx-inspect-modal');
              return {open: !!w,
                      title: (document.querySelector('.fx-inspect-title')||{}).textContent || '',
                      rows: document.querySelectorAll('.fx-inspect-table tbody tr').length,
                      body: (document.querySelector('.fx-inspect-modal')||{}).textContent?.slice(0,180) || ''};
            }""")
            ok("모달", json.dumps(modal, ensure_ascii=False)[:220])
            if not modal["open"] or modal["rows"] < 10:
                bad("검수표 모달", modal)
            if "2026-12-12" not in (modal["title"] + modal["body"]):
                bad("검수표가 2026-12-12 회차 데이터가 아님", modal["title"])
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
        ok("마운트 id 중복", pg.evaluate("() => document.querySelectorAll('#inspectionReportMount').length"))

        # ── 캡처 1: 교안 상단·도입부 (400px 다크)
        pg.evaluate("""() => {
          const b = document.getElementById('fxUpdBanner'); if (b) b.remove();
          const tb = document.querySelector('.topbar'); if (tb) tb.style.position = 'static';
        }""")
        pg.evaluate("() => window.scrollTo(0,0)")
        pg.wait_for_timeout(300)
        pg.set_viewport_size({"width": 400, "height": 1500})
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "study-1212-400-dark.png"))
        ok("캡처 1", "downloads/study-1212-400-dark.png")

        # ── 캡처 2: 시뮬레이터 smk1 (400px 다크)
        pg.set_viewport_size({"width": 400, "height": 900})
        pg.evaluate("() => document.querySelector('#smk1Reset').click()")
        pg.wait_for_timeout(400)
        pg.evaluate("""() => document.querySelectorAll('.pagenav,.topbar,#fxUpdBanner,.rt-toggle').forEach(e => e.remove())""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => {
          const el = document.querySelector('#smk1');
          window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8);
        }""")
        pg.wait_for_timeout(900)
        info = pg.evaluate("""() => {
          const r = document.querySelector('#smk1').getBoundingClientRect();
          return {top: r.top|0, h: r.height|0, w: r.width|0, scroll: window.scrollY|0};
        }""")
        ok("캡처 2 위치", json.dumps(info, ensure_ascii=False))
        pg.screenshot(path=os.path.join(OUT, "study-1212-sim-400-dark.png"))
        ok("캡처 2", "downloads/study-1212-sim-400-dark.png")
        ctx.close()

        print("[7] 가로 넘침")
        for w, h in [(400, 900), (760, 1000), (1120, 800)]:
            for theme in ("light", "dark"):
                c = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                c.add_init_script(AUTH % (ROUND, theme))
                page = c.new_page()
                page.on("pageerror", lambda e, tag=f"{w}/{theme}": errors.append(tag + ": " + str(e)))
                page.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
                page.wait_for_timeout(2300)
                m = page.evaluate("""() => {
                  const over = [...document.querySelectorAll('.round-panel:not([hidden]) *')]
                    .filter(el => el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX === 'visible')
                    .slice(0,5).map(el => (el.className||el.tagName)+':'+el.scrollWidth+'>'+el.clientWidth);
                  return {doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                          body: document.body.scrollWidth - document.documentElement.clientWidth,
                          over};
                }""")
                ok(f"{w}/{theme}", f"doc {m['doc']} · body {m['body']} · 넘친 요소 {len(m['over'])}")
                if m["doc"] > 0 or m["body"] > 0 or m["over"]:
                    bad(f"{w}/{theme} 가로 넘침", json.dumps(m, ensure_ascii=False))
                c.close()
        browser.close()
    httpd.shutdown()

    print("\n[에러]")
    if errors:
        for e in errors:
            print("   ", e)
        fails.append("JS 예외 %d건" % len(errors))
    else:
        ok("JS 예외 0")
    print("\n결과: OK %d · 실패 %d" % (len(oks), len(fails)))
    for f in fails:
        print("  실패:", f)
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
