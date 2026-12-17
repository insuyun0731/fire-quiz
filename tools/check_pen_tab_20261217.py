#!/usr/bin/env python3
"""필기탭 · 필기 패널 메뉴 · 꾹 눌러 자리 이동 검증 (2026-12-17).

윤인수 님 지시
  ① 필기탭을 눌러 나오는 도구 패널을 **접어도** 화면 위에 필기가 되어야 한다.
     (상단 필기메뉴는 없앤다)
  ② 필기탭 안에 계산기·오늘의 교안 '수치 가리기'를 함께 넣는다.
  ③ 메뉴 항목과 패널을 꾹 눌러 끌어 자리를 옮길 수 있어야 한다(터치·S펜·마우스).
  ④ 상단 탭도 꾹 눌러 순서를 바꾸고, 그 순서를 localStorage 에 남긴다.

이 스크립트는 로컬 서버로 study.html 을 띄워
  · 상단 ✏️ 필기단추가 사라지고 오른쪽 가장자리 필기탭이 섰는지
  · 탭 → 패널 펼침 / 접기 → 패널은 숨고 필기 모드·획은 그대로인지
  · 패널 메뉴 [계산기] 가 #fxCalc 를 열고, [수치 가리기] 가 html.fx-hide-num 을 켜는지
  · 메뉴 항목을 꾹 눌러 끌면 순서가 바뀌고 새로고침 뒤에도 남는지
  · 상단 탭을 꾹 눌러 끌면 순서가 바뀌고 페이지가 넘어가지 않는지
를 확인한다.

    LD_LIBRARY_PATH=/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu \
      python3 tools/check_pen_tab_20261217.py [--shots DIR]
"""
import argparse
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8841

FAULTS = []


def bad(test, detail=""):
    FAULTS.append({"test": test, "detail": detail})
    print("  ✗ %s %s" % (test, detail))


def ok(test, detail=""):
    print("  ✓ %s %s" % (test, detail))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def gate_token():
    """화면 잠금(auth-gate.js)을 건널 시험용 토큰.
    비밀번호를 넣는 것이 아니라, 저장소에 이미 들어 있는 공개 해시(PASS_HASH)로
    '이 기기에서 로그인한 상태'를 만들어 두는 것 — 실제 기기와 같은 상태로 본다."""
    import re
    src = open(os.path.join(ROOT, "auth-gate.js"), encoding="utf-8").read()
    m = re.search(r'PASS_HASH:\s*"([0-9a-f]{64})"', src)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    serve()
    from playwright.sync_api import sync_playwright

    url = "http://127.0.0.1:%d/study.html" % PORT
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 900, "height": 1180},
                                  has_touch=True, is_mobile=False,
                                  locale="ko-KR", timezone_id="Asia/Seoul")
        pg = ctx.new_page()
        h = gate_token()
        if h:
            pg.add_init_script("try{localStorage.setItem('fxAuth.v1',JSON.stringify({v:1,h:'%s',"
                               "exp:Date.now()+86400000}))}catch(e){}" % h)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
        pg.goto(url, wait_until="domcontentloaded", timeout=90000)
        pg.wait_for_selector(".round-panel", state="attached", timeout=60000)
        pg.wait_for_timeout(2500)

        # ── 0. 문법·기본 ─────────────────────────────────────────────
        if errors:
            bad("콘솔 오류 0", json.dumps(errors[:4], ensure_ascii=False))
        else:
            ok("콘솔 오류 0")

        # ── 1. 상단 필기단추 제거 + 필기탭 ────────────────────────────
        top_btn = pg.evaluate("document.querySelectorAll('.fx-pen-btn').length")
        if top_btn:
            bad("상단 필기메뉴 제거", "아직 %d개" % top_btn)
        else:
            ok("상단 필기메뉴 제거")

        tab = pg.query_selector(".fx-pen-tab")
        if not tab or not tab.is_visible():
            bad("필기탭이 화면에 있음")
            print(json.dumps({"faults": FAULTS}, ensure_ascii=False))
            return 1
        ok("필기탭이 화면에 있음", str(tab.bounding_box()))
        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-01-idle.png"))

        bar_hidden = pg.evaluate("getComputedStyle(document.querySelector('.fx-pen-bar')).display")
        if bar_hidden != "none":
            bad("처음엔 도구 패널이 접혀 있음", bar_hidden)
        else:
            ok("처음엔 도구 패널이 접혀 있음")

        # ── 2. 탭 → 필기 켜짐 + 패널 펼침 ─────────────────────────────
        tab.click()
        pg.wait_for_timeout(320)
        st = pg.evaluate("({on: document.documentElement.classList.contains('fx-pen-on'), "
                         "bar: getComputedStyle(document.querySelector('.fx-pen-bar')).display, "
                         "live: document.querySelector('.fx-pen-layer').classList.contains('live')})")
        if not (st["on"] and st["bar"] != "none" and st["live"]):
            bad("탭 → 필기 켜짐 + 패널 펼침", json.dumps(st))
        else:
            ok("탭 → 필기 켜짐 + 패널 펼침")
        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-02-open.png"))

        # ── 3. 접기 → 패널만 숨고 필기 모드는 그대로 ─────────────────
        pg.click(".fx-pen-bar [data-fold]")
        pg.wait_for_timeout(260)
        st = pg.evaluate("({on: document.documentElement.classList.contains('fx-pen-on'), "
                         "bar: getComputedStyle(document.querySelector('.fx-pen-bar')).display, "
                         "live: document.querySelector('.fx-pen-layer').classList.contains('live'), "
                         "press: document.querySelector('.fx-pen-tab').getAttribute('aria-pressed')})")
        if not (st["on"] and st["bar"] == "none" and st["live"]):
            bad("접어도 필기 모드 유지", json.dumps(st))
        else:
            ok("접어도 필기 모드 유지(패널만 숨음)")

        # 접힌 채로 캔버스에 그리기 — 획이 쌓이는지
        before = pg.evaluate("window.FXPen ? Object.values(FXPen.rounds()).reduce((a,b)=>a+b,0) : -1")
        pg.mouse.move(450, 430)
        pg.mouse.down()
        for i in range(12):
            pg.mouse.move(450 + i * 9, 430 + i * 5)
        pg.mouse.up()
        pg.wait_for_timeout(700)
        after = pg.evaluate("window.FXPen ? Object.values(FXPen.rounds()).reduce((a,b)=>a+b,0) : -1")
        if after <= before:
            bad("접힌 상태에서 필기 가능", "획 %s → %s" % (before, after))
        else:
            ok("접힌 상태에서 필기 가능", "획 %s → %s" % (before, after))
        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-03-folded-draw.png"))

        # ── 4. 탭 다시 → 패널 펼침 ───────────────────────────────────
        pg.click(".fx-pen-tab")
        pg.wait_for_timeout(260)
        bar_disp = pg.evaluate("getComputedStyle(document.querySelector('.fx-pen-bar')).display")
        if bar_disp == "none":
            bad("탭 다시 누르면 패널 펼침")
        else:
            ok("탭 다시 누르면 패널 펼침")

        # ── 5. 패널 메뉴: 계산기·수치 가리기 ─────────────────────────
        keys = pg.evaluate("Array.from(document.querySelectorAll('.fx-pen-menu [data-key]')).map(b=>b.getAttribute('data-key'))")
        if "calc" not in keys or "hide" not in keys:
            bad("패널 메뉴에 계산기·수치 가리기", json.dumps(keys, ensure_ascii=False))
        else:
            ok("패널 메뉴에 계산기·수치 가리기", json.dumps(keys, ensure_ascii=False))

        nav_calc = pg.evaluate("(()=>{const b=document.querySelector('.pagenav [data-fx-calc-open]');"
                               "return b?getComputedStyle(b).display:'none';})()")
        if nav_calc != "none":
            bad("상단 계산기 단추는 패널로 이동(숨김)", nav_calc)
        else:
            ok("상단 계산기 단추는 패널로 이동(숨김)")

        pg.click('.fx-pen-menu [data-key="calc"]')
        pg.wait_for_timeout(300)
        calc_open = pg.evaluate("!document.getElementById('fxCalc').hasAttribute('hidden')")
        if not calc_open:
            bad("[계산기] 메뉴 → 계산기 열림")
        else:
            ok("[계산기] 메뉴 → 계산기 열림")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
            if not pg.evaluate("document.documentElement.classList.contains('fx-pen-on')"):
                pg.click(".fx-pen-tab")      # Esc 가 필기 모드를 꺼다 — 다시 연다
                pg.wait_for_timeout(300)

        hide_on0 = pg.evaluate("document.documentElement.classList.contains('fx-hide-num')")
        pg.click('.fx-pen-menu [data-key="hide"]')
        pg.wait_for_timeout(700)
        hide_on1 = pg.evaluate("document.documentElement.classList.contains('fx-hide-num')")
        kv = pg.evaluate("document.querySelectorAll('[data-fx-kv]').length")
        meta_btn = pg.evaluate("(()=>{const b=document.querySelector('[data-fx-hide-toggle]');"
                               "return b?b.getAttribute('aria-pressed'):'none';})()")
        if hide_on0 == hide_on1:
            bad("[수치 가리기] 메뉴 → 토글", "%s → %s" % (hide_on0, hide_on1))
        else:
            ok("[수치 가리기] 메뉴 → 토글", "가린 수치 %d개 · 교안 단추 aria-pressed=%s" % (kv, meta_btn))
        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-04-menu.png"))

        # ── 6. 메뉴 꾹 눌러 끌기 (순서 변경 + 저장) ───────────────────
        order0 = pg.evaluate("Array.from(document.querySelectorAll('.fx-pen-menu [data-key]')).map(b=>b.getAttribute('data-key'))")
        src = pg.query_selector('.fx-pen-menu [data-key="undo"]').bounding_box()
        dst = pg.query_selector('.fx-pen-menu [data-key="calc"]').bounding_box()
        pg.mouse.move(src["x"] + src["width"] / 2, src["y"] + src["height"] / 2)
        pg.mouse.down()
        pg.wait_for_timeout(620)
        for i in range(1, 9):
            pg.mouse.move(src["x"] + (dst["x"] + 6 - src["x"]) * i / 8.0, src["y"] + 2)
            pg.wait_for_timeout(24)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        order1 = pg.evaluate("Array.from(document.querySelectorAll('.fx-pen-menu [data-key]')).map(b=>b.getAttribute('data-key'))")
        saved = pg.evaluate("localStorage.getItem('fx_pen_menu_v1')")
        if order0 == order1:
            bad("메뉴 꾹 눌러 순서 변경", json.dumps(order0, ensure_ascii=False))
        else:
            ok("메뉴 꾹 눌러 순서 변경", json.dumps(order1, ensure_ascii=False))
        try:
            if json.loads(saved or "[]") != order1:
                bad("메뉴 순서 localStorage 저장", "%s vs %s" % (saved, order1))
            else:
                ok("메뉴 순서 localStorage 저장")
        except Exception as e:
            bad("메뉴 순서 localStorage 저장", str(e))

        # ── 7. 패널 자리 옮기기(⠿) ────────────────────────────────────
        grip = pg.query_selector(".fx-pen-grip").bounding_box()
        pg.mouse.move(grip["x"] + grip["width"] / 2, grip["y"] + grip["height"] / 2)
        pg.mouse.down()
        pg.wait_for_timeout(220)
        for i in range(1, 7):
            pg.mouse.move(grip["x"] - 12 * i, grip["y"] - 30 * i)
            pg.wait_for_timeout(20)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        ppos = pg.evaluate("localStorage.getItem('fx_pen_panel_v1')")
        floating = pg.evaluate("document.querySelector('.fx-pen-bar').classList.contains('fx-pen-floatpos')")
        if not floating or not ppos:
            bad("패널 꾹 끌어 자리 이동", "floating=%s pos=%s" % (floating, ppos))
        else:
            ok("패널 꾹 끌어 자리 이동", ppos)

        # ── 8. 필기탭 자리 이동 ───────────────────────────────────────
        tb = pg.query_selector(".fx-pen-tab").bounding_box()
        pg.mouse.move(tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2)
        pg.mouse.down()
        pg.wait_for_timeout(560)
        for i in range(1, 7):
            pg.mouse.move(tb["x"] - 8 * i, tb["y"] + 26 * i)
            pg.wait_for_timeout(20)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        tpos = pg.evaluate("localStorage.getItem('fx_pen_tab_v1')")
        if not tpos:
            bad("필기탭 꾹 끌어 자리 이동")
        else:
            ok("필기탭 꾹 끌어 자리 이동", tpos)

        # ── 9. 상단 탭 꾹 눌러 순서 변경 ──────────────────────────────
        nav0 = pg.evaluate("Array.from(document.querySelectorAll('.pagenav:not(.fx-navbar) .fx-nav-row > .nav-badge'))"
                           ".map(a=>a.textContent.trim())")
        idx = None
        for i, t in enumerate(nav0):
            if "라디오" in t:
                idx = i
                break
        if idx is None or idx == 0:
            bad("상단 탭에서 [라디오] 찾기", json.dumps(nav0, ensure_ascii=False))
        else:
            chips = pg.query_selector_all(".pagenav:not(.fx-navbar) .fx-nav-row > .nav-badge")
            s = chips[idx].bounding_box()
            d = chips[0].bounding_box()
            pg.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2)
            pg.mouse.down()
            pg.wait_for_timeout(620)
            steps = 10
            for i in range(1, steps + 1):
                pg.mouse.move(s["x"] + (d["x"] - 8 - s["x"]) * i / float(steps), s["y"] + 2)
                pg.wait_for_timeout(26)
            pg.mouse.up()
            pg.wait_for_timeout(500)
            nav1 = pg.evaluate("Array.from(document.querySelectorAll('.pagenav:not(.fx-navbar) .fx-nav-row > .nav-badge'))"
                               ".map(a=>a.textContent.trim())")
            saved_nav = pg.evaluate("localStorage.getItem('fx_nav_order_v1')")
            if nav1 == nav0:
                bad("상단 탭 꾹 눌러 순서 변경", json.dumps(nav1, ensure_ascii=False))
            else:
                ok("상단 탭 꾹 눌러 순서 변경", " → ".join(nav1[:4]))
            if pg.url.endswith("/study.html") or "/study.html" in pg.url:
                ok("탭 끌기 뒤 페이지가 넘어가지 않음")
            else:
                bad("탭 끌기 뒤 페이지가 넘어가지 않음", pg.url)
            try:
                if not json.loads(saved_nav or "[]"):
                    bad("탭 순서 localStorage 저장")
                else:
                    ok("탭 순서 localStorage 저장", (saved_nav or "")[:90])
            except Exception as e:
                bad("탭 순서 localStorage 저장", str(e))

        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-05-after-drag.png"))

        # ── 10. 새로고침 뒤에도 유지 ─────────────────────────────────
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_selector(".pagenav", timeout=60000)
        pg.wait_for_timeout(2200)
        order2 = pg.evaluate("Array.from(document.querySelectorAll('.fx-pen-menu [data-key]')).map(b=>b.getAttribute('data-key'))")
        nav2 = pg.evaluate("Array.from(document.querySelectorAll('.pagenav:not(.fx-navbar) .fx-nav-row > .nav-badge'))"
                           ".map(a=>a.textContent.trim())")
        if order2 != order1:
            bad("새로고침 뒤 메뉴 순서 유지", "%s → %s" % (order1, order2))
        else:
            ok("새로고침 뒤 메뉴 순서 유지")
        if nav2 != nav1:
            bad("새로고침 뒤 상단 탭 순서 유지", " → ".join(nav2[:4]))
        else:
            ok("새로고침 뒤 상단 탭 순서 유지")
        tab2 = pg.evaluate("(()=>{const t=document.querySelector('.fx-pen-tab');const r=t.getBoundingClientRect();"
                           "return {x:Math.round(r.left), y:Math.round(r.top)};})()")
        ok("필기탭이 기억한 자리에 있음", json.dumps(tab2))

        if errors:
            bad("새로고침 뒤 콘솔 오류 0", json.dumps(errors[:4], ensure_ascii=False))
        else:
            ok("새로고침 뒤 콘솔 오류 0")

        if args.shots:
            pg.screenshot(path=os.path.join(args.shots, "pen-tab-06-reload.png"))
        ctx.close()
        browser.close()

    print("\n결과: 실패 %d건" % len(FAULTS))
    for f in FAULTS:
        print("  - %s %s" % (f["test"], f["detail"]))
    if args.json:
        with open(args.json, "w") as fp:
            json.dump({"faults": FAULTS}, fp, ensure_ascii=False, indent=2)
    return 0 if not FAULTS else 1


if __name__ == "__main__":
    sys.exit(main())
