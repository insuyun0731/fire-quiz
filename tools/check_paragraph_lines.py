#!/usr/bin/env python3
"""교안 문단이 400px 화면에서 몇 줄인지 실측한다 — 「5줄 초과 문단 0건」 확인용.

    LD_LIBRARY_PATH=... python3 tools/check_paragraph_lines.py
    LD_LIBRARY_PATH=... python3 tools/check_paragraph_lines.py --round 2026-12-10 --width 400

`tools/verify_content.py` 의 E-P5-PARA 는 글자 수(180자)로 어림한다. 이 스크립트는
실제 브라우저에서 줄 높이로 나눠 세므로, 어림값과 실측이 갈릴 때 이쪽을 믿는다.

종료 코드 1 — 5줄을 넘는 문단이 하나라도 있으면 그 목록을 보여 준다.
"""
import argparse
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8799


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="교안 문단 줄 수 실측 (400px 기준)")
    ap.add_argument("--page", default="study.html")
    ap.add_argument("--width", type=int, default=400)
    ap.add_argument("--round", default="", help="이 회차만 본다(없으면 전 회차)")
    ap.add_argument("--max-lines", type=float, default=5.4, help="이 줄 수를 넘으면 보고(기본 5.4)")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": args.width, "height": 900})
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));}catch(e){}"
            )
            pg = ctx.new_page()
            pg.goto(f"http://127.0.0.1:{PORT}/{args.page}", wait_until="load", timeout=45000)
            pg.wait_for_timeout(2200)
            rows = pg.evaluate("""() => {
              const out = [];
              document.querySelectorAll('.round-panel').forEach(p => {
                const rid = p.getAttribute('data-round-id') || '';
                p.querySelectorAll('.ch-sec p').forEach(el => {
                  if (el.closest('table') || el.closest('figure')) return;
                  if (el.className && /foot-note|tbl-tip|tbl-cap/.test(el.className)) return;
                  const cs = getComputedStyle(el);
                  const lh = parseFloat(cs.lineHeight) || 0;
                  const lines = lh ? Math.round(el.getBoundingClientRect().height / lh * 10) / 10 : 0;
                  const chars = el.textContent.replace(/\\s+/g, ' ').trim().length;
                  out.push([rid, lines, chars, el.textContent.trim().slice(0, 40)]);
                });
              });
              return out;
            }""")
            browser.close()
    finally:
        httpd.shutdown()

    if args.round:
        rows = [r for r in rows if r[0] == args.round]
    over = [r for r in rows if r[1] > args.max_lines]
    by_round = {}
    for rid, lines, chars, _ in rows:
        by_round.setdefault(rid, [0, 0])
        by_round[rid][0] += 1
        if lines > args.max_lines:
            by_round[rid][1] += 1
    print(f"{args.page} · {args.width}px · 문단 {len(rows)}개")
    for rid in sorted(by_round, reverse=True):
        total, bad = by_round[rid]
        flag = "  ← 5줄 초과" if bad else ""
        print(f"  {rid}  문단 {total:3d} · 초과 {bad}{flag}")
    for r in over:
        print(f"  ✗ {r[0]} {r[1]}줄·{r[2]}자 — {r[3]}…")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
