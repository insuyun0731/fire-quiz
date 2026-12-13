#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-13 점심 60문제 — 실화면 렌더·숫자 채점·노출 검사 (제출 버튼 미클릭, quiz_sync 0건).

    LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/verify_1213.py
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
    ("index", 25, "0.8", True), ("index", 25, ".8", True), ("index", 25, "0.80", True),
    ("index", 25, "0.8 ㎜", True), ("index", 25, "-0.8", False), ("index", 25, "0.,8", True),  # 기존 파서의 쉼표 제거 규칙(2400·2,400 허용)이 남긴 부작용
    ("index", 28, "1.5", True), ("index", 28, "1.50", True), ("index", 28, "1.5 m", True),
    ("index", 28, "-1.5", False), ("index", 28, "2", False),
    ("pe", 18, "2", True), ("pe", 18, "2 m", True), ("pe", 18, "2m", True),
    ("pe", 18, "-2", False), ("pe", 18, "2m/s", False), ("pe", 18, "0.,8", False),
    ("pe", 14, "40", True), ("pe", 14, "40 m", True), ("pe", 14, "60", False),
    ("pe", 12, "60", True), ("pe", 12, "6", False),
    ("pe", 19, "35", True), ("pe", 19, "35 ㎠", True),
    ("index", 11, "제연경계", True), ("index", 11, "제연 경계", True), ("index", 11, "방화구획", False),
    ("index", 19, "높이", True), ("index", 19, "높게", True), ("index", 19, "낮게", False),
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
                check("2026-12-13" in badge, f"[{tag}] 배지 이번 회차", badge)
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
                    pg.screenshot(path=f"{OUT}/{page_name}-1213-400-dark.png", full_page=False)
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
