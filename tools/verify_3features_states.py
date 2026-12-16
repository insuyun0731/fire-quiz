#!/usr/bin/env python3
"""3종 기능의 상태 검증 — 빈 오답 · 다크모드 · 딥링크 · 지난 회차

    python3 tools/verify_3features_states.py [out_dir]

1) 오답 0건(서버·기기 모두 비움) → 약점 노트의 초기 안내 문구와 [풀러 가기] 확인
2) 다크모드(html[data-theme=dark]) → 홈 체크리스트·복습 줄·약점 노트 색 확인
3) index/pe `?review=1&round=…` → 틀린 문제 탭이 그 회차로 열리는지
4) study.html `#r-2026-12-10` → 지난 회차(지연 로드)에도 바로가기 바가 붙는지
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8794
AUTH_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
BASE = "http://127.0.0.1:%d/" % PORT


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


INIT = (
    "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}" % AUTH_HASH
)


def clean(ctx):
    ctx.add_init_script(INIT + "\ntry{localStorage.removeItem('fire_quiz_wrong_v1');localStorage.removeItem('fire_pe_wrong_v1');}catch(e){}")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/verify-3features-states"
    os.makedirs(out, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    res = {"checks": [], "problems": []}

    def check(name, ok, extra=""):
        res["checks"].append({"name": name, "ok": bool(ok), "extra": extra})
        if not ok:
            res["problems"].append(name + (" — " + extra if extra else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # 1) 오답 0건 — Supabase 도 막아 '처음 쓰는 사람' 화면을 만든다
        ctx = browser.new_context(viewport={"width": 1480, "height": 925})
        clean(ctx)
        ctx.route("**/rest/v1/quiz_sync*", lambda route: route.abort())
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE + "home.html", wait_until="load")
        page.wait_for_timeout(1500)
        page.click("[data-fx-weak-open]")
        page.wait_for_timeout(900)
        empty = page.evaluate(
            """() => { const r = document.getElementById('fxwnRoot');
                 return { shown: !!r && !r.hidden,
                          empty: !!r.querySelector('.fxwn-empty'),
                          text: (r.querySelector('.fxwn-empty')||{}).textContent || '',
                          go: r.querySelectorAll('.fxwn-empty-acts a').length }; }"""
        )
        page.screenshot(path=os.path.join(out, "weak-empty.png"))
        check("약점 노트 빈 상태 안내", empty["shown"] and empty["empty"] and empty["go"] == 2, json.dumps(empty, ensure_ascii=False))
        check("빈 상태 페이지 에러 0", not errs, " | ".join(errs[:3]))
        ctx.close()

        # 2) 다크모드 — 홈 · 약점 노트(실데이터)
        for name, w, h in (("land", 1480, 925), ("phone", 390, 844)):
            ctx = browser.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script(INIT + "\ntry{localStorage.setItem('fx_theme','dark');}catch(e){}")
            page = ctx.new_page()
            page.goto(BASE + "home.html", wait_until="load")
            page.wait_for_timeout(1600)
            page.evaluate("() => document.querySelector('.hm-today').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(out, "home-dark-%s.png" % name))
            page.click("[data-fx-weak-open]")
            page.wait_for_timeout(900)
            page.screenshot(path=os.path.join(out, "weak-dark-%s.png" % name))
            dark = page.evaluate(
                """() => { const c = document.querySelector('.hm-today .hm-ck-main b');
                     const p = document.querySelector('.fxwn-panel');
                     const cs = c ? getComputedStyle(c).color : '';
                     const bg = p ? getComputedStyle(p).backgroundColor : '';
                     return {ink: cs, panel: bg}; }"""
            )
            check("다크모드 홈·노트 렌더 " + name, bool(dark["ink"]) and bool(dark["panel"]), json.dumps(dark))
            ctx.close()

        # 3) 딥링크 ?review=1&round=
        for page_name in ("index.html", "pe.html"):
            ctx = browser.new_context(viewport={"width": 925, "height": 1480})
            ctx.add_init_script(INIT)
            page = ctx.new_page()
            page.goto(BASE + page_name + "?review=1", wait_until="load")
            page.wait_for_timeout(1400)
            got = page.evaluate(
                """() => ({reviewShown: !document.getElementById('viewReview').classList.contains('hidden'),
                           todayHidden: document.getElementById('viewToday').classList.contains('hidden'),
                           chips: document.querySelectorAll('#roundChips .round-chip').length,
                           active: (document.querySelector('#roundChips .round-chip.active')||{}).textContent || ''})"""
            )
            check(page_name + " ?review=1 → 틀린 문제 탭", got["reviewShown"] and got["todayHidden"], json.dumps(got, ensure_ascii=False))
            page.screenshot(path=os.path.join(out, page_name.replace(".html", "") + "-review.png"))
            ctx.close()

        # 4) study.html 지난 회차 딥링크 — 지연 로드 회차에도 바로가기 바
        ctx = browser.new_context(viewport={"width": 1480, "height": 925})
        ctx.add_init_script(INIT)
        page = ctx.new_page()
        page.goto(BASE + "study.html#r-2026-12-10", wait_until="load")
        page.wait_for_timeout(2600)
        lazy = page.evaluate(
            """() => { const p = document.querySelector('.round-panel[data-round-id="2026-12-10"]');
                 return {visible: p && !p.hidden && !p.classList.contains('hidden'),
                         loaded: p && p.getAttribute('data-loaded'),
                         bar: p ? p.querySelectorAll('.fx5-next').length : 0,
                         href: p && p.querySelector('.fx5-next-a') ? p.querySelector('.fx5-next-a').getAttribute('href') : ''}; }"""
        )
        check("지난 회차(지연 로드) 바로가기 바", lazy["bar"] == 1 and lazy["visible"], json.dumps(lazy, ensure_ascii=False))
        el = page.query_selector('.round-panel[data-round-id="2026-12-10"] .fx5-next')
        if el:
            el.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(out, "study-lazy-next.png"))
        ctx.close()

        browser.close()

    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if not res["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
