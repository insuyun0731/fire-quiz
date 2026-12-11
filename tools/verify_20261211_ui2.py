#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-11 UI 7건 수정 검증 — 머리말 폭 · 글자 크기 · 스와이프 잠금 · 웹툰 정렬.

    python3 tools/verify_20261211_ui2.py            # 정적 검사만
    LD_LIBRARY_PATH=... python3 tools/verify_20261211_ui2.py --browser
                                                   # 정적 + 실제 Chromium 실측

검사 항목 (실패하면 exit 1)
  A. 정적
    1  fx.css — 폰 머리말 규칙(동기화 배지 ☁️ 압축·제목 최소 폭·글자 손잡이 24px)
    2  fx-readability.css — 9~11px 로 남아 있던 읽는 글(표 캡션·시뮬레이터 설명·fbox small) 보강
    3  fx.js — 최상위 화면 스와이프 잠금(SWIPE_LOCK_PAGES · data-fx-swipe)
    4  preview-private.html — 정렬 손잡이(#pvSort·S.sort·setSort)와
       작품 회차 목록에서도 요일 스와이프(dayListOpen 이 series 를 막지 않음)
    5  sw.js 캐시 버전 · 전 페이지 fx.css?v=50 · fx-readability.css?v=5
  B. 브라우저 (--browser)
    6  머리말 360·390px — 제목 폭 60/80px 이상, 항목끼리 겹침 없음, 화면 밖으로 안 나감
    7  글자 크기 2단계 — 오늘의 공부(sheet)의 읽는 글 12px 미만 0건
    8  웹툰 정렬 — 0화부터 기본, 최신순 전환·기억 (로컬 fire-study-private 이 있을 때)
    9  주요 페이지 390px 라이트/다크 — 가로 넘침 0, 페이지 예외 0
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LIBDIR = "/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBDIR):
    os.environ["LD_LIBRARY_PATH"] = _LIBDIR + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

fails, oks = [], []


def ok(msg, extra=""):
    oks.append(msg)
    print("  OK  " + msg + ((" — " + str(extra)) if extra != "" else ""))


def bad(msg, extra=""):
    fails.append(msg)
    print("  X   " + msg + ((" — " + str(extra)) if extra != "" else ""))


def read(rel):
    with open(os.path.join(HERE, rel), encoding="utf-8") as f:
        return f.read()


PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"


def static_checks():
    print("\n[A] 정적 검사")
    css = read("fx.css")
    checks = [
        ("동기화 배지 ☁️ 압축", ".badge-sync::before" in css and 'content: "☁️"' in css),
        ("제목 최소 폭", re.search(r"\.hub-brand \{ flex: 1 1 auto; min-width: \d+px; \}", css) is not None),
        ("글자 손잡이 24px", re.search(r"@media \(max-width: 560px\)[\s\S]{0,1200}\.fxTxt-btn \{ width: 24px; \}", css) is not None),
    ]
    for name, good in checks:
        (ok if good else bad)("fx.css — " + name)

    rd = read("assets/fx-readability.css")
    for sel in (".fbox small", ".fx5-pair-note", ".tbl-cap", ".fig-cap", ".meta-pill",
                ".pw-narr", ".pw-note", ".pw-hint", "table.cmp.cmp-grid"):
        (ok if sel in rd else bad)("가독성 CSS — %s 보강" % sel)

    js = read("fx.js")
    (ok if "SWIPE_LOCK_PAGES" in js else bad)("fx.js — 최상위 스와이프 잠금 목록")
    (ok if "data-fx-swipe" in js else bad)("fx.js — 페이지별 스와이프 on/off 속성")
    (ok if 'if (swipeLockedOnPage()) return;' in js else bad)("fx.js — 잠긴 페이지는 터치 핸들러를 달지 않음")

    pv = read("preview-private.html")
    for name, cond in [
        ("정렬 손잡이 markup(#pvSort)", 'id="pvSort"' in pv and "data-sort=\"asc\"" in pv),
        ("정렬 상태(S.sort·SORT_KEY)", "sort: \"asc\"" in pv and "fx_wt_sort_v1" in pv),
        ("정렬 적용(setSort·renderList)", "function setSort(" in pv and "var asc = S.sort !== \"desc\";" in pv),
        ("요일 스와이프 — 회차 목록에서도", 'if (!S.listOpen || S.tab !== "serial") return false;' in pv),
    ]:
        (ok if cond else bad)("preview-private — " + name)

    sw = read("sw.js")
    ver = re.search(r'const VERSION = "([^"]+)"', sw).group(1)
    (ok if ver.startswith("2026-12-11") and ver != "2026-12-11e" else bad)("sw.js 캐시 버전", ver)
    pages = ["home.html", "study.html", "radio.html", "index.html", "pe.html", "essay.html",
             "calc.html", "review.html", "preview-private.html"]
    stale = [p for p in pages if "fx.css?v=50" not in read(p)]
    (ok if not stale else bad)("전 페이지 fx.css?v=50", stale[:3])
    stale = [p for p in pages if "fx-readability.css?v=5" not in read(p)]
    (ok if not stale else bad)("전 페이지 fx-readability.css?v=5", stale[:3])


def browser_checks():
    import threading
    import time
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from playwright.sync_api import sync_playwright

    print("\n[B] 브라우저 실측")
    port = 8798

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def handle(self):
            try:
                SimpleHTTPRequestHandler.handle(self)
            except (ConnectionResetError, BrokenPipeError):
                pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), partial(Quiet, directory=HERE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.3)
    base = "http://127.0.0.1:%d/" % port

    def init(theme="light", fxt=1):
        return ("try{localStorage.setItem('fxAuth.v1',JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));"
                "localStorage.setItem('fx_theme','%s');localStorage.setItem('fx_text_size_v1','%d');}catch(e){}"
                % (PASS_HASH, theme, fxt))

    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ── (6) 머리말 ─────────────────────────────────────────
        print("\n[6] 머리말 — 360·390px")
        for width, need in ((360, 60), (390, 80)):
            for pg_name in ("home.html", "study.html", "radio.html", "preview-private.html"):
                ctx = b.new_context(viewport={"width": width, "height": 844}, is_mobile=True, has_touch=True)
                ctx.add_init_script(init())
                pg = ctx.new_page()
                pg.goto(base + pg_name, wait_until="load", timeout=40000)
                pg.wait_for_timeout(1200)
                info = pg.evaluate("""() => {
                    const items=[...document.querySelector('.hub-top').children]
                      .map(e=>({c:(e.className||'').toString().split(' ')[0], r:e.getBoundingClientRect()}))
                      .filter(o=>o.r.width>0);
                    let overlap=false;
                    for(let i=1;i<items.length;i++) if(items[i].r.left < items[i-1].r.right-1) overlap=true;
                    const brand=document.querySelector('.hub-brand').getBoundingClientRect();
                    return {brand: brand.width, overlap,
                            right: Math.max(...items.map(o=>o.r.right)), iw: innerWidth};
                }""")
                tag = "%s %dpx" % (pg_name, width)
                (ok if info["brand"] >= need else bad)("%s 제목 폭" % tag, round(info["brand"]))
                (ok if not info["overlap"] else bad)("%s 항목 겹침 없음" % tag)
                (ok if info["right"] <= info["iw"] + 1 else bad)("%s 화면 밖으로 안 나감" % tag, round(info["right"]))
                ctx.close()

        # ── (7) 글자 크기 2단계 ────────────────────────────────
        print("\n[7] 글자 크기 2단계 — 오늘의 공부")
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_init_script(init(fxt=2))
        pg = ctx.new_page()
        pg.goto(base + "study.html", wait_until="load", timeout=45000)
        pg.wait_for_timeout(2000)
        small = pg.evaluate("""() => {
            const out=[]; const w=document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            while(w.nextNode()){
              const t=w.currentNode, s=(t.nodeValue||'').trim(); if(s.length<6) continue;
              const el=t.parentElement; if(!el || el.closest('svg')) continue;
              if(el.closest('button, a, input, select, textarea, [role="tab"]')) continue;
              if(el.closest('.pw-grid, .pw-modes, .pw-verdict, .pw-hd, .pw-slider')) continue;   /* 조작부·계기판 */
              const cs=getComputedStyle(el); if(cs.display==='none') continue;
              const fs=parseFloat(cs.fontSize);
              if(fs<12 && el.closest('#s151, .card.done, .fx5-pairs, .sheet-head, figure, table')) {
                out.push({fs: Math.round(fs*10)/10, c:(el.className||'').toString().slice(0,30), s:s.slice(0,20)});
              }
            }
            return out.slice(0,8);
        }""")
        (ok if not small else bad)("오늘의 공부 — 읽는 글 12px 미만 0건", small)
        ctx.close()

        # ── (8) 웹툰 정렬 (로컬 비공개 저장소가 있을 때) ─────────
        priv = os.path.join(os.path.dirname(HERE), "fire-study-private")
        if os.path.isdir(os.path.join(priv, "webtoons")):
            print("\n[8] 웹툰 정렬 손잡이")
            import hashlib
            import json
            import urllib.parse

            def route(r, req):
                u = urllib.parse.urlparse(req.url)
                pre = "/repos/insuyun0731/fire-study-private/contents/"
                if not u.path.startswith(pre):
                    return r.continue_()
                rel = urllib.parse.unquote(u.path[len(pre):])
                full = os.path.join(priv, rel)
                if not os.path.exists(full):
                    return r.fulfill(status=404, body="{}", headers={"content-type": "application/json"})
                if os.path.isdir(full):
                    items = []
                    for name in sorted(os.listdir(full)):
                        p = os.path.join(full, name)
                        if os.path.isdir(p):
                            items.append({"name": name, "path": rel + "/" + name, "type": "dir", "sha": "0" * 40})
                        else:
                            blob = open(p, "rb").read()
                            items.append({"name": name, "path": rel + "/" + name, "type": "file",
                                          "sha": hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest(),
                                          "size": len(blob)})
                    return r.fulfill(status=200, body=json.dumps(items), headers={"content-type": "application/json"})
                blob = open(full, "rb").read()
                if "raw" in (req.headers.get("accept") or ""):
                    return r.fulfill(status=200, body=blob, headers={"content-type": "application/octet-stream"})
                import base64
                return r.fulfill(status=200, body=json.dumps({
                    "name": os.path.basename(full), "path": rel, "type": "file",
                    "sha": hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest(),
                    "size": len(blob), "encoding": "base64", "content": base64.b64encode(blob).decode()
                }), headers={"content-type": "application/json"})

            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.add_init_script(init() + "try{localStorage.setItem('fx_private_gh_token','test');localStorage.removeItem('fx_wt_sort_v1');}catch(e){}")
            pg = ctx.new_page()
            pg.route("https://api.github.com/**", route)
            pg.goto(base + "preview-private.html?list=1&day=fri", wait_until="load", timeout=45000)
            pg.wait_for_timeout(2500)
            pg.click(".wt-work-btn")
            pg.wait_for_timeout(900)
            rows = pg.evaluate("[...document.querySelectorAll('#pvListUl .wt-li')].map(li=>li.innerText.split('\\n')[0])")
            (ok if rows and rows[0].startswith("0화") else bad)("기본 정렬 — 0화가 먼저", rows)
            pressed = pg.evaluate("document.querySelector('.wt-sort-btn[aria-pressed=\"true\"]').dataset.sort")
            (ok if pressed == "asc" else bad)("기본 정렬 손잡이 — 0화부터", pressed)
            pg.click(".wt-sort-btn[data-sort='desc']")
            pg.wait_for_timeout(600)
            rows2 = pg.evaluate("[...document.querySelectorAll('#pvListUl .wt-li')].map(li=>li.innerText.split('\\n')[0])")
            (ok if rows2 and rows2[0].startswith("1화") else bad)("최신순 전환 — 1화가 먼저", rows2)
            saved = pg.evaluate("localStorage.getItem('fx_wt_sort_v1')")
            (ok if saved == "desc" else bad)("정렬 기억(localStorage)", saved)
            ctx.close()
        else:
            print("\n[8] 웹툰 정렬 — 건너뜀 (로컬 fire-study-private 없음)")

        # ── (9) 페이지 회귀 ────────────────────────────────────
        print("\n[9] 주요 페이지 — 390px 라이트/다크")
        for pg_name in ("home.html", "study.html", "radio.html", "index.html", "pe.html",
                        "essay.html", "calc.html", "preview-private.html"):
            for theme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
                ctx.add_init_script(init(theme=theme))
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:120]))
                pg.goto(base + pg_name, wait_until="load", timeout=45000)
                pg.wait_for_timeout(1800)
                info = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})")
                tag = "%s %s" % (pg_name, theme)
                (ok if info["sw"] <= info["iw"] + 1 else bad)("%s 가로 넘침 없음" % tag, "%d>%d" % (info["sw"], info["iw"]))
                (ok if not errs else bad)("%s 페이지 예외 없음" % tag, errs[:2])
                ctx.close()
        b.close()

    srv.shutdown()


if __name__ == "__main__":
    static_checks()
    if "--browser" in sys.argv:
        browser_checks()
    print("\n──────────────────────────────")
    print("통과 %d · 실패 %d" % (len(oks), len(fails)))
    sys.exit(1 if fails else 0)
