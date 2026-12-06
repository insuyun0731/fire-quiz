#!/usr/bin/env python3
"""사이트 전체 라이브 점검 — 로컬 서버 + headless Chromium.

    LD_LIBRARY_PATH=... python3 tools/audit_site.py [--only a,b,c] [--json out.json]

각 페이지를 400px·1120px에서 열어
  · 가로 넘침(documentElement.scrollWidth - innerWidth)
  · 콘솔 오류 / 페이지 예외
  · 깨진 이미지(complete && naturalWidth === 0)
  · 400 이상 응답(외부 Supabase study_events 404는 기존 known)
을 모아 출력한다.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8765
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"

PAGES = [
    "home.html", "index.html", "pe.html", "essay.html", "study.html", "radio.html",
    "ai-hub.html", "team-guide.html", "review.html", "calc.html", "offline.html", "study-sim-demo.html",
    "webtoon-pilots-1205.html", "webtoon-weekday-pilots.html",
    "preview-1129.html", "preview-1130.html", "preview-1201.html", "preview-1202.html",
    "preview-1203.html", "preview-1204-1.html", "preview-1204-2.html", "preview-1205.html",
    "preview.html", "preview-private.html",
]

# 로컬 서버에서만 404인 요청 — 실제 배포지에서는 정상
#   study_events : Supabase 테이블 미생성(종전부터 알려진 404)
#   study-log.json : ../study-tracker/ (별도 저장소·별도 사이트) — 라이브 200 확인
KNOWN = ("study_events", "supabase.co", "study-log.json")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = partial(Quiet, directory=ROOT)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def audit(page_names, out_json=None):
    from playwright.sync_api import sync_playwright

    httpd = serve()
    time.sleep(0.3)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name in page_names:
            for width in (400, 1120):
                ctx = browser.new_context(viewport={"width": width, "height": 900})
                ctx.add_init_script(
                    "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}" % PASS_HASH
                )
                page = ctx.new_page()
                console_errs, page_errs, http_errs = [], [], []
                def _console(m):
                    if m.type != "error":
                        return
                    loc = (m.location or {}).get("url", "")
                    if any(k in (loc or "") for k in KNOWN):
                        return  # 알려진 외부 404 — 콘솔에도 같은 문구가 남는다
                    console_errs.append(m.text + (" @ " + loc if loc else ""))

                page.on("console", _console)
                page.on("pageerror", lambda e: page_errs.append(str(e)))
                page.on("response", lambda r: http_errs.append((r.status, r.url)) if r.status >= 400 else None)
                try:
                    page.goto(f"http://127.0.0.1:{PORT}/{name}", wait_until="load", timeout=45000)
                except Exception as e:  # noqa: BLE001
                    results.append({"page": name, "width": width, "fatal": str(e)})
                    ctx.close()
                    continue
                page.wait_for_timeout(1200)
                # 이미지가 늦게 붙는 페이지(웹툰)는 조금 더 기다린다
                try:
                    page.wait_for_function(
                        "() => Array.from(document.images).every(i => i.complete)", timeout=15000
                    )
                except Exception:  # noqa: BLE001
                    pass
                m = page.evaluate(
                    """() => {
                        const de = document.documentElement;
                        const imgs = Array.from(document.images);
                        return {
                            overflow: de.scrollWidth - window.innerWidth,
                            scrollWidth: de.scrollWidth,
                            innerWidth: window.innerWidth,
                            imgTotal: imgs.length,
                            imgBroken: imgs.filter(i => i.complete && i.naturalWidth === 0).map(i => i.currentSrc || i.src).slice(0, 10),
                            imgPending: imgs.filter(i => !i.complete).length,
                            title: document.title,
                        };
                    }"""
                )
                external = [x for x in http_errs if any(k in x[1] for k in KNOWN)]
                local_http = [x for x in http_errs if not any(k in x[1] for k in KNOWN)]
                results.append({
                    "page": name, "width": width, **m,
                    "consoleErrors": console_errs[:8],
                    "pageErrors": page_errs[:5],
                    "httpErrors": [f"{s} {u}" for s, u in local_http][:8],
                    "externalKnown": [f"{s} {u}" for s, u in external][:3],
                })
                if os.environ.get("SHOT") and width == 400:
                    ctx.close()
                    continue
                ctx.close()
        browser.close()
    httpd.shutdown()

    for r in results:
        flag = []
        if r.get("fatal"):
            flag.append("FATAL")
        if r.get("overflow", 0) > 0:
            flag.append(f"OVERFLOW {r['overflow']}px")
        if r.get("imgBroken"):
            flag.append(f"IMG {len(r['imgBroken'])}")
        if r.get("consoleErrors"):
            flag.append(f"CONSOLE {len(r['consoleErrors'])}")
        if r.get("pageErrors"):
            flag.append(f"PAGEERR {len(r['pageErrors'])}")
        if r.get("httpErrors"):
            flag.append(f"HTTP {len(r['httpErrors'])}")
        print(f"{'OK ' if not flag else '❌ '} {r['page']:<32} {r.get('width')}px  "
              f"imgs={r.get('imgTotal', '-')}  " + " | ".join(flag))
        for k in ("imgBroken", "consoleErrors", "pageErrors", "httpErrors", "fatal"):
            if r.get(k):
                print("      ", k, r[k])
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)
    bad = [r for r in results if r.get("fatal") or r.get("overflow", 0) > 0 or r.get("imgBroken")
           or r.get("consoleErrors") or r.get("pageErrors") or r.get("httpErrors")]
    print(f"\n{len(results)} views, {len(bad)} with problems")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--json")
    a = ap.parse_args()
    pages = a.only.split(",") if a.only else PAGES
    sys.exit(audit(pages, a.json))
