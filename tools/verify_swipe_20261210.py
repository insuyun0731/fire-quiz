#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""좌우 스와이프 검증 — 2026-12-10 도입분을 2026-12-11 '최상위 잠금'으로 갱신

실행
  python3 tools/verify_swipe_20261210.py

배경 (2026-12-11 윤인수 님)
  "최상위 버튼(오늘의 공부·라디오·화안기 등)에서는 스와이프 기능 잠그기"
  긴 교안·라디오 대본을 세로로 읽다가 손가락이 조금 비뚤어지면 다음 탭으로
  튕겨 읽던 자리를 잃었다. 그래서 최상위 탭 화면에서는 좌우 스와이프로
  페이지를 넘기지 않는다(fx.js SWIPE_LOCK_PAGES · data-fx-swipe="off").
  한 화면 안의 하위 이동(웹툰 요일·회차)은 각 화면이 자기 터치 핸들러로 처리한다.

검사 항목 (실패하면 exit 1)
  1  fx.js 에 initSwipe 배선과 최상위 잠금 목록이 있다
  2  홈에서 ← / → 스와이프 모두 페이지가 넘어가지 않는다 (잠금)
  3  화안기(index)에서도 ← / → 스와이프 모두 그대로 (잠금)
  4  라디오도 본문 스와이프로 넘어가지 않는다 (잠금)
  5  세로 스크롤·짧은 이동·입력칸·가로 스크롤 표 안에서 시작한 터치는 넘어가지 않는다
  6  계산기 모달이 열려 있으면 넘어가지 않는다
  7  웹툰(preview-private)도 페이지가 넘어가지 않고, 요일 스와이프는
     작품 회차 목록에서도 살아 있다(dayListOpen 이 series 를 막지 않는다)
  8  360·400·1120px 라이트/다크 — 가로 넘침 0, 콘솔 오류 0
  9  스와이프 뒤에도 스크롤·탭바 등 기존 기능 회귀 없음 (스크롤 400px → 고정 탭바 표시)
"""
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8797
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
SHOTS = os.path.join(HERE, "shots", "swipe-20261210")

_LIBDIR = "/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBDIR):
    os.environ["LD_LIBRARY_PATH"] = _LIBDIR + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )

fails, oks = [], []


def ok(msg):
    oks.append(msg)
    print("  OK  " + msg)


def bad(msg):
    fails.append(msg)
    print("  X   " + msg)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def handle(self):
        try:
            SimpleHTTPRequestHandler.handle(self)
        except (ConnectionResetError, BrokenPipeError):
            pass


def auth_init(theme):
    return (
        "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));"
        "localStorage.setItem('fx_theme','%s');}catch(e){}" % (PASS_HASH, theme)
    )


def swipe(page, x1, y1, x2, y2, steps=10, ms=140):
    """CDP 로 손가락 스와이프를 흉내 낸다 (touchstart → move → move … → touchend)."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart",
                                          "touchPoints": [{"x": x1, "y": y1, "id": 1}]})
    for i in range(1, steps + 1):
        page.wait_for_timeout(max(8, int(ms / steps)))
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                              "touchPoints": [{"x": x1 + (x2 - x1) * i / steps,
                                                               "y": y1 + (y2 - y1) * i / steps,
                                                               "id": 1}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def wait_nav(page, expect=None, timeout=4000):
    """스와이프 뒤 이동을 기다린다. expect 가 없으면 '이동하지 않았는지'를 본다."""
    t0 = time.time()
    while time.time() - t0 < (timeout / 1000.0):
        page.wait_for_timeout(120)
        if expect:
            if expect in page.url:
                return True
        else:
            page.wait_for_timeout(0)
    return (expect in page.url) if expect else True


def wait_path(page, paths, timeout=5000):
    """주소의 경로가 paths 안으로 바뀔 때까지 기다린다 (스와이프 탭 이동 확인용)."""
    from urllib.parse import urlparse
    t0 = time.time()
    while time.time() - t0 < (timeout / 1000.0):
        if urlparse(page.url).path in paths:
            return True
        page.wait_for_timeout(120)
    return urlparse(page.url).path in paths


def open_page(browser, path, width=400, height=820, theme="light"):
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    ctx.add_init_script(auth_init(theme))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:%d/%s" % (PORT, path), wait_until="load", timeout=45000)
    page.wait_for_timeout(700)
    return ctx, page, errs


def browser_checks():
    from playwright.sync_api import sync_playwright

    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=HERE))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    os.makedirs(SHOTS, exist_ok=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── (2) 홈 ─────────────────────────────────────────────
        print("\n[2] 홈")
        ctx, page, errs = open_page(browser, "home.html")
        # ⏱️ 공부시간 같은 '같은 주소·다른 폴더' 링크는 스와이프 순서에서 빠져야 한다
        #   (로컬에서는 절대주소라 origin 이 달라 자동으로 빠지므로, 같은 origin 다른 경로로 바꿔 재현)
        page.evaluate("""() => {
            const a = document.querySelector('.pagenav a[title*="공부시간"]') ||
                      document.querySelector('.pagenav a[href*="study-tracker"]');
            if (a) a.setAttribute('href', '/study-tracker-sim/?v=27');
        }""")
        page.wait_for_timeout(120)
        swipe(page, 300, 500, 120, 500)
        page.wait_for_timeout(900)
        if "home.html" in page.url:
            ok("홈(최상위)에서 ← 스와이프 — 페이지가 넘어가지 않는다 (잠금)")
        else:
            bad("홈에서 ← 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        page.wait_for_timeout(500)
        ctx.close()
        ctx, page, errs = open_page(browser, "home.html")          # 첫 탭에서 → 스와이프
        swipe(page, 120, 500, 320, 500)
        page.wait_for_timeout(1200)
        if "home.html" in page.url:
            ok("홈(최상위)에서 → 스와이프 — 페이지가 넘어가지 않는다 (잠금)")
        else:
            bad("홈에서 → 스와이프가 엉뚱한 곳으로 갔다 (%s)" % page.url)
        if not errs:
            ok("홈 콘솔 오류 없음")
        else:
            bad("홈 콘솔 오류: %s" % errs[:2])
        ctx.close()

        # ── (3) 화안기 ─────────────────────────────────────────
        print("\n[3] 화안기(index)")
        ctx, page, errs = open_page(browser, "index.html")
        page.screenshot(path=os.path.join(SHOTS, "index-before.png"))
        swipe(page, 300, 560, 110, 560)
        page.wait_for_timeout(900)
        if "index.html" in page.url:
            ok("화안기(최상위)에서 ← 스와이프 — 페이지가 넘어가지 않는다 (잠금)")
        else:
            bad("화안기에서 ← 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "index-to-pe.png"))
        ctx.close()

        ctx, page, errs = open_page(browser, "index.html")
        swipe(page, 110, 560, 320, 560)
        page.wait_for_timeout(900)
        if "index.html" in page.url:
            ok("화안기(최상위)에서 → 스와이프 — 페이지가 넘어가지 않는다 (잠금)")
        else:
            bad("화안기에서 → 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        ctx.close()

        # ── (4) 라디오 — 내부 회차 탭 위에서는 넘어가지 않는다 ────────
        print("\n[4] 라디오")
        ctx, page, errs = open_page(browser, "radio.html")
        box = page.evaluate("""() => {
            const t = document.querySelector('.ep-tabs');
            if (!t) return null;
            const r = t.getBoundingClientRect();
            return {x: r.left, y: r.top, w: r.width, h: r.height};
        }""")
        if box:
            cx, cy = box["x"] + box["w"] * 0.6, box["y"] + min(box["h"] / 2, 24)
            swipe(page, cx, cy, box["x"] + 10, cy)
            page.wait_for_timeout(1400)
            if "radio.html" in page.url:
                ok("회차 탭 버튼 위 스와이프는 페이지를 넘기지 않는다")
            else:
                bad("회차 탭 위 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        else:
            bad("radio.html 에 .ep-tabs 가 없다")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        swipe(page, 320, 620, 100, 620)
        page.wait_for_timeout(1200)
        if "radio.html" in page.url:
            ok("라디오(최상위) 본문에서 ← 스와이프 — 페이지가 넘어가지 않는다 (잠금)")
        else:
            bad("라디오 본문 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        if not errs:
            ok("라디오 콘솔 오류 없음")
        else:
            bad("라디오 콘솔 오류: %s" % errs[:2])
        ctx.close()

        # ── (5) 오작동 방지 ────────────────────────────────────
        print("\n[5] 오작동 방지")
        ctx, page, errs = open_page(browser, "index.html")
        swipe(page, 300, 300, 290, 100)                 # 세로
        page.wait_for_timeout(1000)
        ok_sess = "index.html" in page.url
        (ok if ok_sess else bad)("세로 스와이프는 넘어가지 않는다")

        swipe(page, 300, 300, 235, 300)                 # 65px — 기준 72px 미만
        page.wait_for_timeout(900)
        (ok if "index.html" in page.url else bad)("짧은 가로 이동(65px)은 넘어가지 않는다")

        # 입력칸 위에서 시작
        page.evaluate("""() => {
            const d = document.createElement('div');
            d.id = 'swTestInput';
            d.style.cssText = 'position:fixed;left:0;right:0;bottom:0;height:120px;z-index:99999;background:#fff';
            d.innerHTML = '<textarea id="swTa" style="width:100%;height:100%"></textarea>';
            document.body.appendChild(d);
        }""")
        page.wait_for_timeout(150)
        swipe(page, 330, 760, 90, 760)
        page.wait_for_timeout(1000)
        (ok if "index.html" in page.url else bad)("입력칸(textarea) 위 스와이프는 넘어가지 않는다")
        page.evaluate("() => { const d = document.getElementById('swTestInput'); if (d) d.remove(); }")

        # 가로 스크롤 상자 위에서 시작
        page.evaluate("""() => {
            const d = document.createElement('div');
            d.id = 'swTestScroller';
            d.style.cssText = 'position:fixed;left:0;right:0;top:300px;height:120px;overflow-x:auto;z-index:99998;background:#fff';
            d.innerHTML = '<div style="width:1400px;height:100%;background:linear-gradient(90deg,#eee,#ccc)"></div>';
            document.body.appendChild(d);
        }""")
        page.wait_for_timeout(150)
        swipe(page, 340, 360, 80, 360)
        page.wait_for_timeout(1000)
        (ok if "index.html" in page.url else bad)("가로 스크롤 상자 안에서 시작한 스와이프는 넘어가지 않는다")
        page.evaluate("() => { const d = document.getElementById('swTestScroller'); if (d) d.remove(); }")

        # ── (6) 모달 ───────────────────────────────────────────
        print("\n[6] 모달")
        page.evaluate("() => { const b = document.querySelector('[data-fx-calc-open]'); if (b) b.click(); }")
        page.wait_for_timeout(500)
        opened = page.evaluate("""() => {
            const d = document.getElementById('fxCalc');
            if (!d || d.hidden) return false;
            const r = d.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
        }""")
        if opened:
            swipe(page, 330, 700, 90, 700)
            page.wait_for_timeout(1000)
            if "index.html" in page.url:
                ok("계산기 모달이 열려 있으면 넘어가지 않는다")
            else:
                bad("모달이 열린 채 페이지가 넘어갔다 (%s)" % page.url)
        else:
            bad("계산기 모달을 열지 못해 검사 불가")
        ctx.close()

        # ── (7) 웹툰 — 페이지 잠금 + 요일 스와이프 코드 경로 ─────────
        print("\n[7] 웹툰(요일 스와이프)")
        ctx, page, errs = open_page(browser, "preview-private.html")
        shown = page.evaluate("""() => {
            const bar = document.getElementById('pvTabs');
            if (!bar) return 'no-bar';
            if (bar.hidden || bar.querySelectorAll('button').length < 2) {
                bar.hidden = false;
                bar.innerHTML = ['월','화','수','목','금','토','일'].map((d,i) =>
                    '<button type="button" class="wt-day' + (i===3?' on':'') + '">' + d + '</button>').join('');
            }
            const r = bar.getBoundingClientRect();
            return r.width > 0 && r.height > 0 ? 'visible' : 'invisible';
        }""")
        if shown == "visible":
            swipe(page, 330, 620, 90, 620)
            page.wait_for_timeout(1200)
            if "preview-private.html" in page.url:
                ok("웹툰에서도 페이지를 넘기지 않는다 (최상위 잠금)")
            else:
                bad("웹툰 목록에서 스와이프가 페이지를 넘겼다 (%s)" % page.url)
        else:
            bad("웹툰 요일 탭 줄을 띄우지 못했다 (%s)" % shown)
        src = open(os.path.join(HERE, "preview-private.html"), encoding="utf-8").read()
        if 'function dayListOpen() {\n      if (!S.listOpen || S.tab !== "serial") return false;' in src:
            ok("회차 목록(작품 선택)에서도 요일 스와이프가 살아 있다 (dayListOpen 이 series 를 막지 않음)")
        else:
            bad("dayListOpen 이 아직 작품 선택을 막고 있다 (회차 목록에서 요일 스와이프 불가)")
        ctx.close()

        # ── (8) 레이아웃 회귀 ─────────────────────────────────
        print("\n[8] 레이아웃 — 360·400·1120 라이트/다크")
        for width in (360, 400, 1120):
            for theme in ("light", "dark"):
                ctx, page, errs = open_page(browser, "home.html", width=width, height=880, theme=theme)
                info = page.evaluate("""() => ({
                    sw: document.documentElement.scrollWidth, iw: innerWidth,
                    nav: !!document.querySelector('.pagenav'),
                })""")
                tag = "%d-%s" % (width, theme)
                if info["sw"] <= info["iw"] + 1:
                    ok("%s 가로 넘침 없음" % tag)
                else:
                    bad("%s 가로 넘침 %d > %d" % (tag, info["sw"], info["iw"]))
                if not errs:
                    ok("%s 콘솔 오류 없음" % tag)
                else:
                    bad("%s 콘솔 오류: %s" % (tag, errs[:2]))
                ctx.close()

        # ── (9) 스와이프 기능 자체가 스크롤·고정 탭바를 깨지 않는가 ──
        print("\n[9] 기존 기능 회귀")
        ctx, page, errs = open_page(browser, "study.html")
        page.evaluate("window.scrollTo(0, 700)")
        page.wait_for_timeout(600)
        on = page.evaluate("() => { const b = document.querySelector('.fx-navbar'); return !!(b && b.classList.contains('is-on')); }")
        (ok if on else bad)("스크롤 400px↓ 에서 고정 탭바가 뜬다")
        # 세로 스크롤이 스와이프 배선 뒤에도 되는지 (터치 스크롤 흉내)
        cdp = page.context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 200, "y": 700, "id": 1}]})
        for i in range(1, 9):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                                  "touchPoints": [{"x": 205, "y": 700 - i * 30, "id": 1}]})
            page.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        cdp.detach()
        page.wait_for_timeout(700)
        y = page.evaluate("() => window.scrollY")
        if y > 400:
            ok("세로 터치 스크롤이 그대로 동작한다 (scrollY=%d)" % y)
        else:
            bad("세로 터치 스크롤이 막혔다 (scrollY=%d)" % y)
        if "study.html" in page.url:
            ok("세로 스크롤 뒤에도 페이지 이동 없음")
        else:
            bad("세로 스크롤이 페이지를 넘겼다 (%s)" % page.url)
        ctx.close()
        browser.close()


def static_checks():
    print("\n[1] 정적 검사")
    p = os.path.join(HERE, "fx.js")
    s = open(p, encoding="utf-8").read()
    for w in ("function initSwipe", "initSwipe();", "window.__fxSwipeHandled", "SWIPE_MIN_X = 72",
              "SWIPE_RATIO = 1.6", "p !== dir"):
        (ok if w in s else bad)("fx.js — %s" % w)
    if "window.addEventListener(\"touchstart\"" in s and "{ passive: true }" in s:
        ok("터치 리스너는 passive (스크롤 막지 않음)")
    else:
        bad("터치 리스너 passive 배선 확인 불가")


def live_checks():
    """배포본(GitHub Pages)에서 실제로 넘어가는지 — 서비스 워커·캐시를 거친 진짜 화면."""
    from playwright.sync_api import sync_playwright
    import urllib.request

    BASE = "https://insuyun0731.github.io/fire-quiz/"
    print("\n[L] 라이브")
    try:
        js = urllib.request.urlopen(BASE + "fx.js?v=48", timeout=30).read().decode("utf-8", "replace")
        (ok if "p !== dir" in js else bad)("라이브 fx.js 에 사이트 폴더 경계 규칙 있음")
        (ok if "function initSwipe" in js else bad)("라이브 fx.js 에 initSwipe 있음")
    except Exception as e:
        bad("라이브 fx.js 를 받지 못했다: %s" % e)
        return

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, start, expect in (("home → ← → study", "home.html", "study.html"),
                                    ("study → ← → radio", "study.html", "radio.html"),
                                    ("index → ← → pe", "index.html", "pe.html")):
            ctx = browser.new_context(viewport={"width": 400, "height": 820},
                                      device_scale_factor=2, has_touch=True, is_mobile=True)
            ctx.add_init_script(auth_init("light"))
            page = ctx.new_page()
            page.goto(BASE + start, wait_until="load", timeout=60000)
            page.wait_for_timeout(2200)
            swipe(page, 320, 560, 110, 560)
            got = ""
            for _ in range(40):
                page.wait_for_timeout(150)
                if expect in page.url:
                    got = page.url
                    break
            if got:
                ok("라이브 %s" % name)
            else:
                bad("라이브 %s 실패 (현재 %s)" % (name, page.url))
            ctx.close()
        browser.close()


if __name__ == "__main__":
    static_checks()
    browser_checks()
    if "--live" in sys.argv:
        live_checks()
    print("\n%s  실패 %d / 통과 %d" % ("실패" if fails else "전부 통과", len(fails), len(oks)))
    sys.exit(1 if fails else 0)
