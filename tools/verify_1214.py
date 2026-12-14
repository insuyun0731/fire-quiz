#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-14 점심 60문제 — 실화면 렌더·숫자 채점·노출 검사 (제출 버튼 미클릭, quiz_sync 0건).

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_1214.py
"""
import json
import mimetypes
import pathlib
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path("/workspace/work/fire-quiz")
ORIGIN = "http://local.fire-quiz.test"
OUT = "/workspace/downloads"
AUTH_TOKEN = json.dumps({"v": 1, "h": "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",
                         "exp": 9999999999999})

CASES = [
    # (page, qid, 입력, 기대)
    ("index", 11, "4", True), ("index", 11, "4개", True), ("index", 11, "3", False),
    ("index", 20, "20", True), ("index", 20, "20분", True), ("index", 20, "60", False),
    ("index", 22, "9.3", True), ("index", 22, "9.30", True), ("index", 22, "9.3㎡", True),
    ("index", 22, "9", False), ("index", 22, "93", False),
    ("index", 27, "74", True), ("index", 27, "74℃", True), ("index", 27, "38", False),
    ("index", 30, "10", True), ("index", 30, "3", False),
    ("pe", 10, "102", True), ("pe", 10, "102㎜", True), ("pe", 10, "150", False),
    ("pe", 12, "1", True), ("pe", 12, "1개", True), ("pe", 12, "2", False),
    ("pe", 18, "175", True), ("pe", 18, "175%", True), ("pe", 18, "150", False),
    ("pe", 24, "3.7", True), ("pe", 24, "3.70", True), ("pe", 24, "3", False),
    ("pe", 26, "152", True), ("pe", 26, "152㎜", True), ("pe", 26, "101", False),
    ("pe", 29, "0.5", True), ("pe", 29, ".5", True), ("pe", 29, "0.50", True), ("pe", 29, "1", False),
    ("pe", 30, "65", True), ("pe", 30, "65㎜", True), ("pe", 30, "50", False),
]

fails = []


def check(cond, msg, extra=""):
    print(("  OK  " if cond else "  ✗   ") + msg + ((" — " + str(extra)) if extra != "" else ""))
    if not cond:
        fails.append(msg)


def serve(ctx, blocked, writes):
    def handler(route, request):
        url = request.url
        if not url.startswith(ORIGIN):
            blocked.append(url)
            if request.method != "GET":
                writes.append(f"{request.method} {url}")
            return route.abort()
        rel = urlparse(url).path.lstrip("/") or "index.html"
        path = (ROOT / rel).resolve()
        if not str(path).startswith(str(ROOT.resolve())) or not path.is_file():
            return route.fulfill(status=404, body="not found")
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix == ".js":
            ctype = "application/javascript"
        if path.suffix == ".json":
            ctype = "application/json"
        route.fulfill(status=200, body=path.read_bytes(), headers={"content-type": ctype + "; charset=utf-8"})
    ctx.route("**/*", handler)


blocked, writes = [], []
with sync_playwright() as p:
    b = p.chromium.launch()

    # ── 1) 렌더: 400·900 px 라이트·다크 ──
    for theme in ("light", "dark"):
        for w in (400, 900):
            ctx = b.new_context(viewport={"width": w, "height": 900}, device_scale_factor=1)
            ctx.add_init_script("try{localStorage.setItem('fx_theme','%s')}catch(e){}" % theme)
            ctx.add_init_script("try{localStorage.setItem('fxAuth.v1', %s)}catch(e){}" % json.dumps(AUTH_TOKEN))
            serve(ctx, blocked, writes)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            pg.on("console", lambda m: errs.append("console: " + m.text)
                  if (m.type == "error" and "Failed to load resource" not in m.text) else None)
            for page_name in ("index", "pe"):
                pg.goto(f"{ORIGIN}/{page_name}.html", wait_until="load")
                pg.wait_for_timeout(700)
                tag = f"{page_name} {w}-{theme}"
                badge = pg.inner_text("#roundBadge")
                check("2026-12-14" in badge, f"[{tag}] 배지 이번 회차", badge)
                pre = pg.evaluate("() => (document.body.innerText.match(/\\(정답\\)|✅/g) || []).length")
                check(pre == 0, f"[{tag}] 채점 전 정답 표식 0", pre)
                pg.click("#startBtn")
                pg.wait_for_selector("#questionsWrap .card", state="visible")
                cards = pg.locator("#questionsWrap .card").count()
                check(cards == 30, f"[{tag}] 카드 30장", cards)
                over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                check(over <= 1, f"[{tag}] 가로 넘침 0", over)
                pre2 = pg.evaluate("() => (document.getElementById('questionsWrap').innerText.match(/\\(정답\\)|✅/g) || []).length")
                check(pre2 == 0, f"[{tag}] 문제 화면 정답 표식 0", pre2)
                if w == 400 and theme == "dark":
                    pg.screenshot(path=f"{OUT}/{page_name}-1214-400-dark.png", full_page=False)
            check(not errs, f"[{w}-{theme}] 콘솔·페이지 오류 0", errs[:3])
            ctx.close()

    # ── 2) 숫자 채점 회귀 (실제 채점 함수 직접 호출, 제출 버튼 미클릭) ──
    ctx = b.new_context()
    ctx.add_init_script("try{localStorage.setItem('fxAuth.v1', %s)}catch(e){}" % json.dumps(AUTH_TOKEN))
    serve(ctx, blocked, writes)
    bad = []
    for page_name in ("index", "pe"):
        pg = ctx.new_page()
        pg.goto(f"{ORIGIN}/{page_name}.html", wait_until="load")
        pg.wait_for_timeout(600)
        for qid in sorted({c[1] for c in CASES if c[0] == page_name}):
            vals = [c for c in CASES if c[0] == page_name and c[1] == qid]
            res = pg.evaluate(
                "([qid, vals]) => { const q = QUESTIONS.find(x => String(x.id) === String(qid));"
                " return vals.map(v => isBlankAnswer(q, v)); }",
                [qid, [c[2] for c in vals]])
            for (c, r) in zip(vals, res):
                ok = (bool(r) == c[3])
                check(ok, f"채점 {page_name} Q{qid} '{c[2]}' → {c[3]}", "got %s" % bool(r))
        pg.close()
    ctx.close()
    b.close()

check(not writes, "quiz_sync 등 비GET 요청 0건", writes[:3])
print("\n실패", len(fails))
if fails:
    raise SystemExit(2)
