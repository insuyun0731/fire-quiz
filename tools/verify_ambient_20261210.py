#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""집중 배경음(assets/fx-ambient.js) 검증 — 2026-12-10

실행
  python3 tools/verify_ambient_20261210.py          # 로컬 파일 + 헤드리스 브라우저
  python3 tools/verify_ambient_20261210.py --live   # 라이브(GitHub Pages) HTTP 확인까지

검사 항목 (실패하면 exit 1)
  1  study.html 이 assets/fx-ambient.js?v=1 을 불러오고, 파일이 있다
  2  sw.js CORE_URLS 에 assets/fx-ambient.js 가 있고 VERSION 이 2026-12-10f 이상
  3  위젯이 빗소리·로파이·모닥불 3종과 볼륨 0~100, localStorage 저장을 갖는다
  4  360·400·1120px 라이트/다크에서 상단 칩이 화면 밖으로 넘치지 않고
     제목·배지·테마 버튼과 겹치지 않는다 (가로 스크롤 0)
  5  패널을 열면 화면 안에 들어오고 3종·슬라이더가 보인다
  6  재생 → 세 종류 모두 소리(RMS)가 나고, 정지하면 0 으로 떨어진다
  7  종류·볼륨이 localStorage 에 남고, 다시 열면 복원된다
  8  페이지 안 <audio> 가 재생되면 배경음이 자동으로 멈춘다
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = "https://insuyun0731.github.io/fire-quiz/"
PORT = 8793
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
SHOTS = "/workspace/downloads/ambient-20261210"   # 저장소 밖(다른 검증 스크립트와 같은 관례)

fails, oks = [], []

# 이 작업 환경의 헤드리스 크로미움은 NSS 라이브러리를 따로 둔다 (없으면 그냥 둔다)
_LIBDIR = "/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBDIR):
    os.environ["LD_LIBRARY_PATH"] = _LIBDIR + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )


def ok(msg):
    oks.append(msg)
    print("  OK  " + msg)


def bad(msg):
    fails.append(msg)
    print("  X   " + msg)


# ── 1. 정적 검사 ────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적 검사")
    p = os.path.join(HERE, "study.html")
    s = open(p, encoding="utf-8").read()
    if 'src="assets/fx-ambient.js?v=1"' in s:
        ok("study.html → assets/fx-ambient.js?v=1")
    else:
        bad("study.html 에 fx-ambient.js 연결이 없다")

    a = os.path.join(HERE, "assets", "fx-ambient.js")
    if os.path.isfile(a):
        src = open(a, encoding="utf-8").read()
        ok("assets/fx-ambient.js 존재 (%d bytes)" % os.path.getsize(a))
    else:
        bad("assets/fx-ambient.js 없음")
        return

    for w in ("빗소리", "로파이", "모닥불"):
        if w in src:
            ok("소리 종류 '%s'" % w)
        else:
            bad("소리 종류 '%s' 누락" % w)
    for w in ("localStorage", "fx_ambient_v1", 'type = "range"', "min = \"0\"", "max = \"100\""):
        if w in src:
            ok("요건 %s" % w)
        else:
            bad("요건 %s 누락" % w)

    sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
    if '"./assets/fx-ambient.js"' in sw:
        ok("sw.js CORE_URLS 에 fx-ambient.js")
    else:
        bad("sw.js CORE_URLS 에 fx-ambient.js 없음")
    m = re.search(r'const VERSION = "([^"]+)"', sw)
    if m and m.group(1) >= "2026-12-10f":
        ok("sw.js VERSION = %s" % m.group(1))
    else:
        bad("sw.js VERSION 이 낮다: %s" % (m.group(1) if m else "?"))


# ── 2. 브라우저 검사 ────────────────────────────────────────────
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser_checks():
    from playwright.sync_api import sync_playwright

    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=HERE))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    os.makedirs(SHOTS, exist_ok=True)
    url = "http://127.0.0.1:%d/study.html" % PORT

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        # ── (4)(5) 레이아웃 ────────────────────────────────
        print("\n[4] 레이아웃 — 360·400·1120 라이트/다크")
        for width in (360, 400, 1120):
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": width, "height": 860}, device_scale_factor=2)
                ctx.add_init_script(
                    "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));"
                    "localStorage.setItem('fx_theme','%s');}catch(e){}" % (PASS_HASH, theme)
                )
                page = ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.goto(url, wait_until="load", timeout=45000)
                page.wait_for_timeout(900)
                tag = "%d-%s" % (width, theme)
                info = page.evaluate(
                    """() => {
                      const chip = document.querySelector('[data-fx-ambient]');
                      const td = document.querySelector('[data-theme-toggle]');
                      const top = document.querySelector('.topbar');
                      if (!chip) return {missing: true};
                      const r = chip.getBoundingClientRect(), t = td ? td.getBoundingClientRect() : null;
                      const row = chip.parentElement.getBoundingClientRect();
                      const topR = top.getBoundingClientRect();
                      return {
                        w: innerWidth, sw: document.documentElement.scrollWidth,
                        chip: {l:r.left, r:r.right, t:r.top, b:r.bottom, h:r.height},
                        theme: t ? {l:t.left, r:t.right, t:t.top, b:t.bottom} : null,
                        row: {l:row.left, r:row.right, h:row.height},
                        top: {l:topR.left, r:topR.right, h:topR.height},
                        brand: (() => { const b = document.querySelector('.hub-brand'); if(!b) return null;
                          const x = b.getBoundingClientRect(); return {w:x.width, h:x.height}; })(),
                        overflowX: getComputedStyle(document.documentElement).overflowX
                      };
                    }"""
                )
                if info.get("missing"):
                    bad("%s 위젯 없음" % tag)
                    ctx.close()
                    continue
                c = info["chip"]
                if c["l"] >= 0 and c["r"] <= info["w"] + 0.5:
                    ok("%s 칩 화면 안 (%.0f~%.0f / %d)" % (tag, c["l"], c["r"], info["w"]))
                else:
                    bad("%s 칩 넘침 (%.0f~%.0f / %d)" % (tag, c["l"], c["r"], info["w"]))
                if info["theme"] and c["r"] <= info["theme"]["l"] + 0.5:
                    ok("%s 테마 버튼과 안 겹침" % tag)
                else:
                    bad("%s 테마 버튼과 겹침 %s %s" % (tag, c, info["theme"]))
                if info["sw"] <= info["w"] + 1:
                    ok("%s 가로 스크롤 없음 (scrollWidth %d)" % (tag, info["sw"]))
                else:
                    bad("%s 가로 넘침 scrollWidth %d > %d" % (tag, info["sw"], info["w"]))
                if info["brand"] and info["brand"]["w"] >= 44 and info["brand"]["h"] <= 52:
                    ok("%s 제목 영역 정상 (%.0fpx)" % (tag, info["brand"]["w"]))
                else:
                    bad("%s 제목 영역 눌림 %s" % (tag, info["brand"]))

                # 패널
                page.click(".fxAmb-more")
                page.wait_for_timeout(220)
                pin = page.evaluate(
                    """() => {
                      const p = document.getElementById('fxAmbPop');
                      if (!p || p.hidden) return {hidden: true};
                      const r = p.getBoundingClientRect();
                      return {l:r.left, r:r.right, t:r.top, b:r.bottom, w:r.width,
                              kinds: document.querySelectorAll('.fxAmb-kind').length,
                              slider: !!p.querySelector('input[type=range]'),
                              vw: innerWidth, vh: innerHeight,
                              sw: document.documentElement.scrollWidth};
                    }"""
                )
                if pin.get("hidden"):
                    bad("%s 패널이 안 열린다" % tag)
                elif pin["l"] >= 0 and pin["r"] <= pin["vw"] + 0.5 and pin["b"] <= pin["vh"] + 0.5:
                    ok("%s 패널 화면 안 (%.0f~%.0f, %d×?)" % (tag, pin["l"], pin["r"], pin["kinds"]))
                else:
                    bad("%s 패널 넘침 %s" % (tag, pin))
                if pin.get("kinds") == 3 and pin.get("slider"):
                    ok("%s 패널에 3종·슬라이더" % tag)
                else:
                    bad("%s 패널 내용 부족 %s" % (tag, pin))
                if pin.get("sw", 0) <= pin.get("vw", 0) + 1:
                    ok("%s 패널 열어도 가로 스크롤 없음" % tag)
                else:
                    bad("%s 패널 열면 가로 넘침" % tag)

                page.screenshot(path=os.path.join(SHOTS, "hdr-%s.png" % tag))
                if errs:
                    bad("%s 페이지 오류 %s" % (tag, errs[:2]))
                else:
                    ok("%s 페이지 오류 없음" % tag)
                ctx.close()

        # ── (6)(7)(8) 동작 ────────────────────────────────
        print("\n[6] 오디오 동작")
        ctx = browser.new_context(viewport={"width": 400, "height": 860}, device_scale_factor=2)
        ctx.add_init_script(
            "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}"
            % PASS_HASH
        )
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url, wait_until="load", timeout=45000)
        page.wait_for_timeout(800)

        st = page.evaluate("() => window.FXAmbient && window.FXAmbient.state()")
        if st and st["kind"] and not st["playing"]:
            ok("처음엔 정지 상태 (종류 %s, 볼륨 %s)" % (st["kind"], st["vol"]))
        else:
            bad("초기 상태 이상 %s" % (st,))

        for kind in ("rain", "fire", "lofi"):
            page.evaluate("k => { window.FXAmbient.kind(k); window.FXAmbient.play(); }", kind)
            # 로파이는 첫 렌더에 잠깐 걸린다
            for _ in range(24):
                page.wait_for_timeout(250)
                s = page.evaluate("() => window.FXAmbient.state()")
                if s["scene"] == kind:
                    break
            page.wait_for_timeout(900)
            lvl = 0
            for _ in range(8):
                lvl = max(lvl, page.evaluate("() => window.FXAmbient.level()"))
                page.wait_for_timeout(120)
            s = page.evaluate("() => window.FXAmbient.state()")
            if s["playing"] and s["scene"] == kind and s["ctx"] == "running" and lvl > 0.002:
                ok("%s 재생 — ctx=%s, RMS %.4f" % (kind, s["ctx"], lvl))
            else:
                bad("%s 재생 실패 state=%s rms=%.5f" % (kind, s, lvl))
            page.screenshot(path=os.path.join(SHOTS, "playing-%s.png" % kind))

        # 볼륨 반영
        page.evaluate("() => window.FXAmbient.volume(1)")
        page.wait_for_timeout(500)
        loud = page.evaluate("() => window.FXAmbient.level()")
        page.evaluate("() => window.FXAmbient.volume(0.1)")
        page.wait_for_timeout(600)
        quiet = page.evaluate("() => window.FXAmbient.level()")
        if quiet < loud:
            ok("볼륨 100%%→10%% RMS %.4f → %.4f" % (loud, quiet))
        else:
            bad("볼륨이 소리에 반영되지 않음 %.4f → %.4f" % (loud, quiet))
        page.evaluate("() => window.FXAmbient.volume(0.45)")
        page.wait_for_timeout(300)

        # 패널에서 3종·볼륨 표시가 상태와 맞는가
        page.click(".fxAmb-more")
        page.wait_for_timeout(250)
        panel = page.evaluate(
            """() => {
              const on = document.querySelector('.fxAmb-kind.on');
              const v = document.querySelector('.fxAmb-vol output');
              return {on: on && on.getAttribute('data-kind'), vol: v && v.textContent,
                      l: document.getElementById('fxAmbPop').getBoundingClientRect().left};
            }"""
        )
        if panel["on"] == "lofi" and panel["vol"].strip() == "45%":
            ok("패널 표시 = 상태 (로파이 · 45%)")
        else:
            bad("패널 표시 불일치 %s" % (panel,))
        page.screenshot(path=os.path.join(SHOTS, "panel-400.png"))
        page.click(".fxAmb-x")
        page.wait_for_timeout(150)

        # (8) 라디오/오디오가 재생되면 자동 정지
        page.evaluate(
            """() => {
              const a = document.createElement('audio');
              a.id = 'testAudio';
              a.src = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAgD4AAAB9AAACABAAZGF0YQAAAAA=';
              document.body.appendChild(a);
            }"""
        )
        page.evaluate("() => document.getElementById('testAudio').play().catch(()=>{})")
        page.wait_for_timeout(500)
        s = page.evaluate("() => window.FXAmbient.state()")
        if not s["playing"]:
            ok("오디오 재생 감지 → 배경음 자동 정지%s" % (" (autoPaused)" if s["autoPaused"] else ""))
        else:
            bad("오디오가 재생돼도 배경음이 계속 난다")
        page.wait_for_timeout(500)
        page.evaluate("() => { const a=document.getElementById('testAudio'); a.pause(); a.remove(); }")

        # (7) 저장·복원
        page.evaluate("() => window.FXAmbient.kind('fire')")
        page.evaluate("() => window.FXAmbient.volume(0.62)")
        page.wait_for_timeout(300)
        saved = page.evaluate("() => localStorage.getItem('fx_ambient_v1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(800)
        st2 = page.evaluate("() => window.FXAmbient.state()")
        if st2 and st2["kind"] == "fire" and abs(st2["vol"] - 0.62) < 0.02 and not st2["playing"]:
            ok("저장·복원 %s (재생은 자동 시작 안 함)" % saved)
        else:
            bad("저장 복원 실패 %s / %s" % (saved, st2))

        page.click(".fxAmb-main")
        page.wait_for_timeout(1200)
        s3 = page.evaluate("() => window.FXAmbient.state()")
        lvl = page.evaluate("() => window.FXAmbient.level()")
        page.click(".fxAmb-main")
        page.wait_for_timeout(900)
        s4 = page.evaluate("() => window.FXAmbient.state()")
        lvl2 = page.evaluate("() => window.FXAmbient.level()")
        if s3["playing"] and lvl > 0.002 and not s4["playing"] and lvl2 < 0.002:
            ok("칩 클릭만으로 재생(%.4f) / 정지(%.5f)" % (lvl, lvl2))
        else:
            bad("칩 토글 이상 %s/%s rms %.4f→%.5f" % (s3, s4, lvl, lvl2))

        # 스크롤로 머리말이 사라져도 왼쪽 아래 단추로 끌 수 있다
        page.evaluate("() => window.FXAmbient.play()")
        page.wait_for_timeout(900)
        page.evaluate("() => window.scrollTo(0, 1200)")
        page.wait_for_timeout(700)
        mini = page.evaluate(
            """() => {
              const m = document.getElementById('fxAmbMini');
              if (!m) return null;
              const r = m.getBoundingClientRect();
              return {on: m.classList.contains('on'), l: r.left, t: r.top, b: r.bottom,
                      vw: innerWidth, vh: innerHeight};
            }"""
        )
        if mini and mini["on"] and mini["l"] >= 0 and mini["b"] <= mini["vh"] + 1:
            ok("스크롤 중 왼쪽 아래 정지 단추 표시 (%.0f, %.0f)" % (mini["l"], mini["b"]))
        else:
            bad("스크롤 중 정지 단추 없음 %s" % (mini,))
        page.screenshot(path=os.path.join(SHOTS, "scrolled-mini-400.png"))
        page.click("#fxAmbMini")
        page.wait_for_timeout(900)
        s5 = page.evaluate("() => window.FXAmbient.state()")
        lv5 = page.evaluate("() => window.FXAmbient.level()")
        if not s5["playing"] and lv5 < 0.002:
            ok("정지 단추로 소리 꺼짐 (RMS %.5f)" % lv5)
        else:
            bad("정지 단추가 안 먹힌다 %s rms %.4f" % (s5, lv5))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(300)

        if errs:
            bad("동작 중 페이지 오류 %s" % errs[:3])
        else:
            ok("동작 중 페이지 오류 없음")

        ctx.close()
        browser.close()
    httpd.shutdown()


def live_checks():
    print("\n[--live] 라이브 확인")
    for p in ("assets/fx-ambient.js", "study.html", "sw.js"):
        try:
            r = urllib.request.urlopen(LIVE + p + "?t=%d" % int(time.time()), timeout=20)
            body = r.read()
            if r.status != 200:
                bad("live %s HTTP %s" % (p, r.status))
                continue
            if p == "assets/fx-ambient.js" and b"FXAmbient" not in body:
                bad("live fx-ambient.js 내용이 비었다")
                continue
            if p == "study.html" and b"assets/fx-ambient.js" not in body:
                bad("live study.html 에 위젯 연결이 없다")
                continue
            ok("live %s 200 (%d bytes)" % (p, len(body)))
        except Exception as e:  # noqa: BLE001
            bad("live %s 실패 %s" % (p, e))


def main():
    static_checks()
    browser_checks()
    if "--live" in sys.argv:
        live_checks()
    print("\n결과: OK %d / 실패 %d" % (len(oks), len(fails)))
    for f in fails:
        print("  - " + f)
    print("스크린샷:", SHOTS)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
