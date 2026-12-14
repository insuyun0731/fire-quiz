#!/usr/bin/env python3
"""상단 탭 줄 · 요일 탭 잘림 0건 + 작품 제목 검색 검증 (2026-12-14).

윤인수 님 지시
 ① 상단 칩 바(⋯)와 요일 탭(완결)의 오른쪽 끝이 화면 밖으로 잘려 나감
 ② 갤탭은 넓으니 ⋯ 로 숨기지 말고 모든 탭을 한 줄에 펼칠 것
 ③ 웹툰 검색에서 작품 제목(『하버 나이트』·『심야 라이브!』…)으로도 찾을 것

이 스크립트는
 · preview-private.html 을 로컬 저장소(fire-study-private)로 가로채 띄우고(토큰 없이)
 · 360~1024px 폭마다 ⑴ 가로 넘침 0 ⑵ 마지막 칩·⋯·완결 탭의 오른쪽이 컨테이너 안
   ⑶ 600px 이상에서는 ⋯ 가 사라지고 열한 개 탭이 모두 한 줄에 서는지 재고
 · 작품 제목 검색이 작품 카드 + 회차로 나오는지 확인한다.

    LD_LIBRARY_PATH=/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu \
      python3 tools/check_nav_tabs_20261214.py [--shots DIR] [--json out.json]
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.path.join(os.path.dirname(ROOT), "fire-study-private")
PORT = 8831

WIDTHS = [360, 390, 412, 480, 600, 700, 753, 800, 900, 1024]
PAGES = [("preview-private.html", "?list=1&day=mon"), ("study.html", ""), ("home.html", "")]

TITLES = ["하버 나이트", "심야 라이브", "하버나이트", "블루 섀도우", "레드 스트라이크", "코드네임 제로", "물분무", "12-10"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def gh_route(route):
    url = route.request.url
    if "/contents/" not in url:
        return route.continue_()
    rel = unquote(url.split("/contents/", 1)[1].split("?")[0])
    fs = os.path.join(PRIVATE, rel)
    if os.path.isdir(fs):
        items = []
        for name in sorted(os.listdir(fs)):
            p = os.path.join(fs, name)
            items.append({
                "name": name, "path": rel + "/" + name,
                "type": "dir" if os.path.isdir(p) else "file",
                "sha": hashlib.sha1((p + str(os.path.getmtime(p))).encode()).hexdigest(),
                "size": os.path.getsize(p) if os.path.isfile(p) else 0,
            })
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(items))
    if os.path.isfile(fs):
        ctype = "image/jpeg" if fs.lower().endswith((".jpg", ".jpeg")) else "text/plain; charset=utf-8"
        with open(fs, "rb") as f:
            return route.fulfill(status=200, content_type=ctype, body=f.read())
    return route.fulfill(status=404, content_type="application/json", body='{"message":"Not Found"}')


INIT = (
    "try{localStorage.setItem('fx_private_gh_token','test-token');"
    "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
    "localStorage.setItem('fx_theme','light');}catch(e){}"
)

# 상단 탭 줄 — 넘침·잘림 계측
NAV = """() => {
  const nav = document.querySelector('header .pagenav') || document.querySelector('.pagenav');
  if (!nav) return { noNav: true };
  const navR = nav.getBoundingClientRect();
  const cs = getComputedStyle(nav);
  const padR = parseFloat(cs.paddingRight) || 0;
  const items = [...nav.children].filter(el => !el.classList.contains('nav-sep') && !el.hasAttribute('data-fx-more'));
  const btn = nav.querySelector(':scope > .fx-nav-more-btn');
  const vis = el => el && el.getBoundingClientRect().width > 0;
  const rightOf = el => el ? Math.round(el.getBoundingClientRect().right) : null;
  const rows = new Set(items.map(el => Math.round(el.getBoundingClientRect().top)));
  const panel = document.querySelector('[data-fx-more-panel]');
  return {
    vw: window.innerWidth,
    navScrollW: nav.scrollWidth, navClientW: nav.clientWidth,
    navRight: Math.round(navR.right), padR: Math.round(padR),
    itemsShown: items.filter(vis).length,
    itemNames: items.filter(vis).map(el => (el.textContent || '').trim().slice(0, 8)),
    rows: rows.size,
    lastItemRight: Math.max(...items.filter(vis).map(rightOf), -1),
    btnShown: vis(btn), btnRight: rightOf(btn),
    panelCount: panel ? panel.querySelectorAll('.nav-badge').length : 0,
    wide: window.innerWidth >= 600
  };
}"""

TABS = """() => {
  const t = document.querySelector('#pvTabs');
  if (!t || t.hidden) return { noTabs: true };
  const tr = t.getBoundingClientRect();
  const kids = [...t.children];
  const last = kids[kids.length - 1];
  const lr = last.getBoundingClientRect().right;
  return { vw: window.innerWidth, tabsLeft: Math.round(tr.left), tabsRight: Math.round(tr.right),
           n: kids.length, lastRight: Math.round(lr), labels: kids.map(k => k.textContent.trim()),
           scrollW: t.scrollWidth, clientW: t.clientWidth,
           docScrollW: document.documentElement.scrollWidth };
}"""

SEARCH = """() => {
  const ul = document.querySelector('#pvListUl');
  const cards = [...ul.querySelectorAll('.wt-work .wt-work-name')].map(e => e.textContent.trim());
  const rows = [...ul.querySelectorAll('.wt-li .wt-li-title')].map(e => e.textContent.trim());
  return { cards, rows, cnt: (document.querySelector('#pvListCount') || {}).textContent,
           noneOn: document.querySelector('#pvListNone').classList.contains('on') };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    from playwright.sync_api import sync_playwright

    if args.shots:
        os.makedirs(args.shots, exist_ok=True)
    httpd = serve()
    fails, rows = [], []
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        # ── ① 폭별 레이아웃 ─────────────────────────────────────────
        for page, qs in PAGES:
            for vw in (WIDTHS if page == "preview-private.html" else [360, 480, 600, 753, 800, 1024]):
                ctx = b.new_context(viewport={"width": vw, "height": 900}, service_workers="block")
                ctx.add_init_script(INIT)
                ctx.route("https://api.github.com/**", gh_route)
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(page + ": " + str(e)[:160]))
                pg.goto(f"http://127.0.0.1:{PORT}/{page}{qs}", wait_until="load", timeout=60000)
                pg.wait_for_timeout(2200 if page == "preview-private.html" else 1200)
                navi = pg.evaluate(NAV)
                tabi = pg.evaluate(TABS) if page == "preview-private.html" else {"noTabs": True}
                docW = pg.evaluate("() => document.documentElement.scrollWidth")
                rec = {"page": page, "vw": vw, "nav": navi, "tabs": tabi, "docScrollW": docW}
                rows.append(rec)

                def bad(msg):
                    fails.append(f"{page} {vw}px — {msg}")

                if docW > vw + 1:
                    bad(f"가로 넘침 {docW - vw}px")
                if not navi.get("noNav"):
                    if navi["btnShown"] and navi["btnRight"] is not None and navi["btnRight"] > navi["navRight"] - 4:
                        bad(f"⋯ 오른쪽 잘림 (btn {navi['btnRight']} vs nav {navi['navRight']})")
                    if navi["wide"]:
                        if navi["btnShown"]:
                            bad("600px 이상인데 ⋯ 가 남아 있음")
                        if navi["panelCount"]:
                            bad(f"600px 이상인데 ⋯ 안에 {navi['panelCount']}개가 숨껴져 있음")
                        if navi["itemsShown"] < 11:
                            bad(f"한 줄에 선 탭이 {navi['itemsShown']}개 (11개여야 함)")
                        if navi["rows"] > 1:
                            bad(f"탭이 {navi['rows']}줄로 접힘")
                        # 753px 이상에서는 스크롤 없이 다 들어가야 한다(갤탭 세로 800 포함).
                        # 600~752px 대는 큰 폰 가로·작은 태블릿 폭 — 다 못 들어가는 폭이면
                        #   숨기지 않고 그 줄을 민다(스크롤 가능 + 가로 넘침 없음) 상태면 통과.
                        over = navi["lastItemRight"] > navi["navRight"] + 1
                        if over and vw >= 753:
                            bad(f"마지막 탭이 오른쪽으로 {navi['lastItemRight'] - navi['navRight']}px 넘침")
                        if over and vw < 753 and navi["navScrollW"] <= navi["navClientW"] + 2:
                            bad("넘쳤는데 그 줄을 밀 수도 없음")
                if not tabi.get("noTabs"):
                    if tabi["n"] != 8:
                        bad(f"요일 탭이 {tabi['n']}개")
                    if tabi["lastRight"] > tabi["tabsRight"] - 1:
                        bad(f"완결 탭 오른쪽 잘림 (last {tabi['lastRight']} vs tabs {tabi['tabsRight']})")
                    if tabi["scrollW"] > tabi["clientW"] + 1:
                        bad(f"요일 탭 가로 넘침 {tabi['scrollW'] - tabi['clientW']}px")
                if args.shots:
                    pg.screenshot(path=f"{args.shots}/{page.replace('.html','')}-{vw}.png", clip={"x": 0, "y": 0, "width": vw, "height": 240})
                ctx.close()

        # ── ② 작품 제목 검색 ────────────────────────────────────────
        sres = []
        for start in ("?list=1&day=mon", "?list=1&tab=pilot", "?list=1&day=done"):
            ctx = b.new_context(viewport={"width": 800, "height": 1000}, service_workers="block")
            ctx.add_init_script(INIT)
            ctx.route("https://api.github.com/**", gh_route)
            pg = ctx.new_page()
            pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html{start}", wait_until="load", timeout=60000)
            pg.wait_for_timeout(2200)
            for q in TITLES:
                pg.fill("#pvListQ", "")
                pg.fill("#pvListQ", q)
                pg.wait_for_timeout(400)
                r = pg.evaluate(SEARCH)
                r["q"] = q
                r["from"] = start
                sres.append(r)
            # 카드 눌러 작품 회차 목록이 열리는지 (첫 화면에서 한 번만)
            if start == "?list=1&day=mon":
                pg.fill("#pvListQ", "하버 나이트")
                pg.wait_for_timeout(400)
                pg.click("#pvListUl .wt-work [data-series]")
                pg.wait_for_timeout(600)
                home = pg.evaluate("() => { const h = document.querySelector('#pvSeriesHome'); return { hidden: h.hidden, title: (h.querySelector('.wt-sh-title')||{}).textContent, rows: document.querySelectorAll('#pvListUl .wt-li').length }; }")
                sres.append({"q": "__card_click__", "from": start, "cards": [], "rows": [], "home": home})
            ctx.close()
        b.close()
    httpd.shutdown()

    for r in sres:
        if r.get("q") == "__card_click__":
            if r["home"]["hidden"] or not r["home"]["title"] or not r["home"]["rows"]:
                fails.append(f"검색 카드 클릭 실패: {r['home']}")
            continue
        # 제목 검색 — 작품 이름이 든 검색어는 작품 카드가 떠야 한다
        if r["q"] in ("하버 나이트", "심야 라이브", "하버나이트", "블루 섀도우", "레드 스트라이크", "코드네임 제로"):
            if not r["cards"]:
                fails.append(f"제목 검색 '{r['q']}' ({r['from']}) — 작품 카드 0장")
            if not r["rows"]:
                fails.append(f"제목 검색 '{r['q']}' ({r['from']}) — 회차 0건")
        elif not r["rows"]:
            fails.append(f"검색 '{r['q']}' ({r['from']}) — 회차 0건")
        if r["noneOn"] and (r["cards"] or r["rows"]):
            fails.append(f"검색 '{r['q']}' — '없음' 안내가 같이 떠 있음")

    out = {"fails": fails, "pages": rows, "search": sres, "pageErrors": errs}
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({"fails": fails, "pageErrors": errs[:5]}, ensure_ascii=False, indent=1))
    for r in rows:
        n, t = r["nav"], r["tabs"]
        print(f"{r['page']:22s} {r['vw']:5d}px  탭{n.get('itemsShown','-'):>3} 줄{n.get('rows','-')} ⋯{'있' if n.get('btnShown') else '없'} "
              f"마지막우{n.get('lastItemRight','-'):>4}/{n.get('navRight','-')}  요일탭우{t.get('lastRight','-'):>4}/{t.get('tabsRight','-'):>4}  문서{r['docScrollW']}")
    for s in sres:
        if s.get("q") != "__card_click__":
            print(f"  검색 {s['q']:10s} {s['from']:18s} 카드{len(s['cards'])} 회차{len(s['rows'])} {s['cnt']}")
    print("실패", len(fails), "건")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
