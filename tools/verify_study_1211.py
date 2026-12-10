#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-11 제15장 연결송수관설비 교안 게시 검증 (로컬 서버 + Playwright).

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_study_1211.py

검사
  1  study.html 로드 · JS 예외 0
  2  상단 탭 라벨 8개
  3  회차 칩 — 2026-12-11 활성 · 2026-12-10 · 2026-12-09
  4  시뮬레이터 cs1 경계(30.9/31.0·11층·69.9/70.0)
  5  시뮬레이터 cs2 — 기본 0.200(손실 0.020) · 70 m 복구 0.354 · 손실 0이면 0.220
  6  시뮬레이터 cs3 — 기준층 라벨 · 함 1·4·7 · 80×80 초과
  7  검수표 버튼·모달(2026-12-11 데이터)
  8  단원 메타 — 3줄 골격 7 · 계산 카드 10(전부 4탭) · 숫자 짝
  9  회차 전환 — 2026-12-09 조각 로드 후 복귀
 10  가로 넘침 0 (400·760·900·1120·1480 × 라이트·다크)
 11  캡처 2장 → /workspace/downloads/
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads"
PORT = 8811
ROUND = "2026-12-11"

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


def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    httpd = serve()
    errors = []
    summary = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── 실화면 검사 (400px 다크)
        ctx = browser.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
        ctx.add_init_script(AUTH % (ROUND, "dark"))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("400/dark: " + str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2600)

        print("[1] 로드")
        t = pg.title()
        ok("문서 제목", t)
        ok("열린 회차", pg.evaluate("() => document.querySelector('.round-panel:not([hidden])').dataset.roundId"))

        print("[2] 상단 탭 라벨")
        labels = pg.evaluate("""() => [...document.querySelectorAll('.pagenav .nav-badge')]
            .map(a => a.textContent.replace(/\\s+/g,' ').trim())""")
        need = ["🏠 홈", "⏱️ 공부시간", "📚 오늘의 공부", "🎧 라디오", "🔥 화안기",
                "📝 기술사", "✍️ 서술형", "🎨 예습 웹툰"]
        for n in need:
            ok("탭 " + n, "있음" if any(x.startswith(n) for x in labels) else "없음")
            if not any(x.startswith(n) for x in labels):
                fails.append("탭 " + n)

        print("[3] 회차 칩")
        chips = pg.evaluate("""() => [...document.querySelectorAll('#roundChips .round-chip')]
            .slice(0,4).map(c => c.dataset.round + (c.classList.contains('active') ? '*' : ''))""")
        ok("칩 목록", ", ".join(chips))
        if not (chips and chips[0].startswith(ROUND + "*")):
            bad("첫 칩이 최신 회차 활성", chips)
        ok("칩 제목", pg.evaluate("() => (document.querySelector('#roundChips .rt-t')||{}).textContent || ''"))

        p1211 = f'.round-panel[data-round-id="{ROUND}"]'

        def vals(js):
            return pg.evaluate(js)

        print("[4] 시뮬레이터 ① 경계")
        def c1(h, floor):
            pg.evaluate("""([h,f]) => {
              const H = document.querySelector('#cs1Hr'), F = document.querySelector('#cs1Fr');
              if (H) { H.value = h; H.dispatchEvent(new Event('input',{bubbles:true})); H.dispatchEvent(new Event('change',{bubbles:true})); }
              if (F) { F.value = f; F.dispatchEvent(new Event('input',{bubbles:true})); F.dispatchEvent(new Event('change',{bubbles:true})); }
            }""", [h, floor])
            pg.wait_for_timeout(120)
            return pg.evaluate("""() => [...document.querySelectorAll('.pw-sim#cs1 .pw-chip')].map(c => c.textContent)""")
        for h, f, want in [(30.9, 10, "건식"), (31.0, 10, "습식"), (20, 11, "습식")]:
            got = c1(h, f)
            joined = " | ".join(got)
            ok(f"① {h} m/{f}층", joined[:90])
            if want not in joined:
                bad(f"① {h} m/{f}층 판정에 '{want}' 없음", joined)

        print("[5] 시뮬레이터 ② 손실항")
        def c2(press, n, hose):
            pg.evaluate("""([p,n,k]) => {
              const P = document.querySelector('#cs2Pr'), N = document.querySelector('#cs2Nr'), K = document.querySelector('#cs2Kr');
              P.value = p; N.value = n; K.value = k;
              [P,N,K].forEach(el => { el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); });
            }""", [press, n, hose])
            pg.wait_for_timeout(120)
            return pg.evaluate("""() => ({
              av: document.querySelector('#cs2Av').textContent,
              lo: document.querySelector('#cs2Lo').textContent,
              e6: document.querySelector('#cs2E6').textContent,
              js: document.querySelector('#cs2Js').textContent,
              chips: [...document.querySelectorAll('#cs2 .pw-chip')].map(c => c.textContent)
            })""")
        r = c2(1.20, 3, 0)
        ok("② 기본 — 가용압/손실", r["av"] + " / " + r["lo"])
        ok("② 기본 — 검산", r["e6"])
        ok("② 기본 — 목표 타일", r["js"])
        ok("② 기본 — 칩", " || ".join(r["chips"])[:120])
        if r["av"].strip() != "0.200" or r["lo"].strip() != "0.020":
            bad("② 기본값이 0.200/0.020 이 아님", r)
        if "0.980 − 0.020" not in r["e6"]:
            bad("② 검산식에 손실항 없음", r["e6"])
        r2 = c2(1.20, 2, 0)
        ok("② 손실 0(방수구 2개) — 가용압", r2["av"])
        if r2["av"].strip() != "0.220":
            bad("② 손실 0에서 0.220 이 아님", r2["av"])
        pg.click("#cs2Fix")
        pg.wait_for_timeout(200)
        r3 = pg.evaluate("""() => ({av: document.querySelector('#cs2Av').textContent,
                                    p: document.querySelector('#cs2Pr').value,
                                    e6: document.querySelector('#cs2E6').textContent})""")
        ok("② 70 m 복구", r3["av"] + " ㎫ (P=" + r3["p"] + ")")
        if r3["av"].strip() != "0.354":
            bad("② 70 m 복구가 0.354 가 아님", r3)

        print("[6] 시뮬레이터 ③ 기준층")
        label = pg.evaluate("""() => document.querySelector('#cs3Er').closest('.pw-slider').querySelector('label').textContent.replace(/\\s+/g,' ').trim()""")
        ok("③ 입력 라벨", label)
        if "피난층과 가장 가까운" not in label or "기준층" not in label:
            bad("③ 입력 라벨에 기준층·피난층과 가장 가까운 방수구 설치층 표기 없음", label)
        hint = pg.evaluate("""() => [...document.querySelectorAll('#cs3 .pw-hint')].map(e=>e.textContent).join(' ')""")
        ok("③ 안내 문장", hint[:80] + " …")
        if "지하·지상" not in hint or "면제" not in hint:
            bad("③ 안내 문장에 면제·지하·지상 별도 확인 없음", hint)
        fl = pg.evaluate("() => document.querySelector('#cs3Fl').textContent")
        ok("③ 함 층", fl)
        if not fl.strip().startswith("1·4·7·10·13"):
            bad("③ 기본 함 층이 1·4·7·10·13 아님", fl)
        pg.evaluate("""() => {
          const A = document.querySelector('#cs3Ar'), B = document.querySelector('#cs3Br');
          A.value = 80; B.value = 80;
          [A,B].forEach(el => { el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); });
        }""")
        pg.wait_for_timeout(200)
        over = pg.evaluate("""() => ({L: document.querySelector('#cs3L').textContent,
                                      over: document.querySelector('#cs3Over').textContent,
                                      chip: document.querySelector('#cs3ChipA').textContent})""")
        ok("③ 80×80", json.dumps(over, ensure_ascii=False))
        if over["over"].strip() == "0.0":
            bad("③ 80×80 에서 초과분이 0", over)
        pg.click("#cs3Fix")
        pg.wait_for_timeout(200)

        print("[7] 검수표")
        btn = pg.locator(f"{p1211} [data-inspection-btn]")
        ok("검수표 버튼", btn.count())
        if btn.count() != 1:
            bad("검수표 버튼 개수", btn.count())
        else:
            btn.first.click()
            pg.wait_for_timeout(400)
            modal = pg.evaluate("""() => {
              const w = document.querySelector('.fx-inspect-modal');
              return {open: !!w,
                      title: (document.querySelector('.fx-inspect-title')||{}).textContent || '',
                      when: (document.querySelector('.fx-inspect-when')||{}).textContent || '',
                      rows: document.querySelectorAll('.fx-inspect-table tbody tr').length,
                      stats: [...document.querySelectorAll('.fx-inspect-stat')].map(e=>e.textContent).join(' / ')};
            }""")
            ok("모달 열림", json.dumps(modal, ensure_ascii=False)[:140])
            if not modal["open"]:
                bad("검수표 모달이 열리지 않음", modal)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
        dup = pg.evaluate("() => document.querySelectorAll('#inspectionReportMount').length")
        ok("검수표 마운트 id 중복 없음", dup)
        if dup != 1:
            bad("#inspectionReportMount 개수", dup)

        print("[8] 단원 메타")
        meta = pg.evaluate(f"""() => {{
          const p = document.querySelector('{p1211}');
          const calcs = [...p.querySelectorAll('.fx5-calc')];
          return {{
            skel: p.querySelectorAll('.fx5-skel').length,
            calc: calcs.length,
            calc4: calcs.filter(c => c.hasAttribute('data-fx5-calc-4')).length,
            pairs: p.querySelectorAll('.fx5-pairs').length,
            rev: p.querySelectorAll('.fx5-rev').length,
            toc: document.querySelectorAll('#fx5Toc li').length
          }};
        }}""")
        ok("5차 요소", json.dumps(meta, ensure_ascii=False))
        if meta["skel"] != 7:
            bad("3줄 골격 7개 아님", meta["skel"])
        if meta["calc"] < 8:
            bad("계산 카드 8개 미만", meta["calc"])
        if meta["calc4"] != meta["calc"]:
            bad("계산 4탭이 아닌 카드 있음", meta)
        if meta["rev"] < 1:
            bad("개정 뱃지 없음", meta)

        # 캡처용 정리 — 붙박이 상단바·새 버전 배너는 그림에서 뺀다(실제 화면 동작은 그대로)
        pg.evaluate("""() => {
          const b = document.getElementById('fxUpdBanner'); if (b) b.remove();
          const tb = document.querySelector('.topbar'); if (tb) tb.style.position = 'static';
        }""")
        # ── 캡처 1: 상단 + 첫 화면 + 숫자 짝 (400px 다크, 긴 뷰포트)
        pg.evaluate("() => window.scrollTo(0,0)")
        pg.wait_for_timeout(200)
        pg.set_viewport_size({"width": 400, "height": 1700})
        pg.wait_for_timeout(400)
        pg.evaluate(f"""() => {{
          const p = document.querySelector('{p1211}');
          const pairs = p.querySelector('.fx5-pairs');
          if (pairs) pairs.scrollIntoView({{block:'start'}});
        }}""")
        pg.wait_for_timeout(400)
        # 숫자 짝 카드가 첫 화면 아래에 걸치도록 살짝 위로
        pg.evaluate("() => window.scrollBy(0, -430)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "study-1211-400-dark.png"))
        ok("캡처 1", "downloads/study-1211-400-dark.png")

        print("[9] 회차 전환")
        # 400px 에서는 회차 칩이 '회차 목록' 토글 뒤에 접혀 있다(기존 동작)
        titles = pg.evaluate("""() => [...document.querySelectorAll('#roundChips .round-chip')]
            .slice(0,4).map(c => c.dataset.round + ':' + ((c.querySelector('.rt-t')||{}).textContent||''))""")
        ok("칩 제목(색인)", " | ".join(titles))
        if not any("2026-12-09:자동화재탐지설비" in t for t in titles):
            bad("2026-12-09 칩 제목이 색인에서 오지 않음", titles)
        if pg.locator("#roundChips .rt-toggle").count():
            pg.click("#roundChips .rt-toggle")
            pg.wait_for_timeout(300)
            ok("회차 목록 토글 열림", pg.evaluate("() => document.getElementById('roundChips').className"))
        pg.click("#roundChips .round-chip[data-round='2026-12-09']")
        pg.wait_for_timeout(2500)
        r09 = pg.evaluate("""() => {
          const p = document.querySelector('.round-panel[data-round-id="2026-12-09"]');
          return {open: p && !p.hasAttribute('hidden'),
                  lazy: p ? p.hasAttribute('data-lazy') : null,
                  secs: p ? p.querySelectorAll('.ch-sec').length : 0,
                  badge: (document.getElementById('roundBadge')||{}).textContent};
        }""")
        ok("2026-12-09 조각 로드", json.dumps(r09, ensure_ascii=False))
        if not r09["open"] or r09["secs"] < 8:
            bad("2026-12-09 회차가 열리지 않음", r09)
        pg.click(f"#roundChips .round-chip[data-round='{ROUND}']")
        pg.wait_for_timeout(1200)
        ok("복귀 배지", pg.evaluate("() => document.getElementById('roundBadge').textContent"))

        # ── 캡처 2: 시뮬레이터 ② 기본 상태(1.20 ㎫·100 m·방수구 3개 → 손실 0.020 포함 0.200 ㎫)
        pg.click("#cs2Reset")
        pg.wait_for_timeout(400)
        pg.set_viewport_size({"width": 400, "height": 900})
        pg.wait_for_timeout(300)
        # 상단바·알림 배너는 그림에서 뺀다(붙박이·고정 요소라 요소 캡처에 끼어든다)
        pg.evaluate("""() => {
          document.querySelectorAll('.pagenav,.topbar,#fxUpdBanner,.rt-toggle').forEach(e => e.remove());
        }""")
        pg.wait_for_timeout(400)
        box = pg.evaluate("""() => {
          const el = document.querySelector('#cs2'); const r = el.getBoundingClientRect();
          return {x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height};
        }""")
        pg.screenshot(path=os.path.join(OUT, "study-1211-sim-400-dark.png"), full_page=True,
                      clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": min(box["h"], 1400)})
        ok("캡처 2", "downloads/study-1211-sim-400-dark.png")
        ctx.close()

        # ── [10] 넘침 검사 (5 폭 × 2 테마)
        print("[10] 가로 넘침")
        for w, h in [(400, 900), (760, 1000), (900, 1400), (1120, 800), (1480, 925)]:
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
                summary.append({"vp": f"{w}/{theme}", **m})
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

    print("\n결과: PASS" if not fails else "\n결과: FAIL %d건" % len(fails))
    for f in fails:
        print("  -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
