#!/usr/bin/env python3
"""12-12 점심 60문제 숫자 채점 회귀검사 (2026-12-12 P0).

공개 소스(index.html·pe.html)의 실제 채점 함수를 헤드리스 Chromium 안에서 그대로 호출한다.
  · 문항 데이터도 페이지가 들고 있는 QUESTIONS 를 쓴다(재구현 없음).
  · http(s) 요청은 전부 끊어 quiz_sync 쓰기가 0건이 되게 한다.
  · 저장소 밖 경로를 --root 로 주면 그 판본(수정 전 커밋 등)을 같은 검사로 돌린다.

사용:
  LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/regress_numeric_1212.py
  LD_LIBRARY_PATH=/workspace/.local/chromeflat python3 tools/regress_numeric_1212.py --root /tmp/fq-old --json out.json
"""
import argparse
import json
import mimetypes
import pathlib
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ORIGIN = "http://local.fire-quiz.test"

# auth-gate 토큰(로컬 사본 전용). 실제 서비스 인증을 건드리지 않는다.
AUTH_TOKEN = json.dumps({"v": 1, "h": "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",
                         "exp": 9999999999999})

# (페이지, 문항 id, 입력, 기대값)
CASES = [
    # ── 화안기(index.html) ──────────────────────────────
    ("index", 5, "40", True), ("index", 5, "40 ㎩", True), ("index", 5, "40Pa", True),
    ("index", 5, "12.5", False), ("index", 5, "40 12.5", False), ("index", 5, "40 ㎩ 이상", False),
    ("index", 6, "12.5", True), ("index", 6, "12.50", True), ("index", 6, "12.5 ㎩", True),
    ("index", 6, "12.5Pa", True), ("index", 6, "１２.５", True),
    ("index", 6, "-12.5", False), ("index", 6, "12.5/2", False), ("index", 6, "12.5 m", False),
    ("index", 6, "x12.5kg", False), ("index", 6, "12", False), ("index", 6, "12.5kg", False),
    ("index", 6, "12.5 12.5", False),
    ("index", 7, "110", True), ("index", 7, "110 N", True), ("index", 7, "110n", True),
    ("index", 7, "-110", False), ("index", 7, "110kg", False), ("index", 7, "110 N/m", False),
    ("index", 9, "5", True), ("index", 9, "5 ㎩", True), ("index", 9, "5.0", True),
    ("index", 9, "50", False), ("index", 9, "-5", False),
    ("index", 13, "0.7", True), ("index", 13, ".7", True), ("index", 13, "0.70", True),
    ("index", 13, "0.7 ㎧", True), ("index", 13, "0.7 m/s", True), ("index", 13, ".7m/s", True),
    ("index", 13, "-0.7", False), ("index", 13, "0.7/2", False), ("index", 13, "0.5", False),
    ("index", 13, "0.7 m", False),
    ("index", 15, "1", True), ("index", 15, "1개", True), ("index", 15, "한", True),
    ("index", 15, "2", False), ("index", 15, "2개", False), ("index", 15, "1층", False),
    ("index", 20, "5.6", True), ("index", 20, "5.6 m", True), ("index", 20, "5.6m", True),
    ("index", 20, "5.6 ㎥", False), ("index", 20, "6.5", False),
    ("index", 21, "0.06", True), ("index", 21, ".06", True), ("index", 21, "0.06 ㎡", True),
    ("index", 21, "0.06 m2", True), ("index", 21, "0.6", False), ("index", 21, "0.06m", False),
    ("index", 22, "0.058", True), ("index", 22, ".058", True),
    ("index", 22, "0.058 ㎥/s", True), ("index", 22, ".058 m3/s", True),
    ("index", 22, "0.058㎥/s", True),
    ("index", 22, "0.058 m/s", False), ("index", 22, "0.058/2", False),
    ("index", 22, "0.05", False), ("index", 22, "0.058 ㎥", False),
    ("index", 29, "0.8", True), ("index", 29, "0.8 m", True), ("index", 29, "0.8m", True),
    ("index", 29, "0.8 ㎜", False), ("index", 29, "0.8 1.5", False),
    # 글자 문항은 종전 규칙 그대로
    ("index", 1, "부속실", True), ("index", 1, "부속 실", True), ("index", 1, "전실", False),
    ("index", 4, "전용 수직풍도", True), ("index", 4, "수직풍도", True),
    ("index", 4, "전용수직풍도", True), ("index", 4, "배출용 수직풍도", False),
    ("index", 17, "닫힌", True), ("index", 17, "닫힘", True), ("index", 17, "열린", False),
    ("index", 19, "방연풍량", True), ("index", 19, "누설량", False),
    ("index", 25, "풍량조절장치", True), ("index", 25, "풍량 조절장치", True),
    ("index", 25, "풍량계", False),

    # ── 기술사(pe.html) ─────────────────────────────────
    ("pe", 5, "84", True), ("pe", 5, "84 N", True), ("pe", 5, "84kg", False), ("pe", 5, "-84", False),
    ("pe", 6, "28", True), ("pe", 6, "28 ㎩", True), ("pe", 6, "28N", False),
    ("pe", 7, "11.2", True), ("pe", 7, "11.2 ㎏f", True), ("pe", 7, "11.2kgf", True),
    ("pe", 7, "11.2 kgf", True), ("pe", 7, "11.2 N", False), ("pe", 7, "11.2/2", False),
    ("pe", 13, "1.05", True), ("pe", 13, "1.05 ㎥/s", True), ("pe", 13, "1.05 m3/s", True),
    ("pe", 13, "1.05 ㎥", False), ("pe", 13, "-1.05", False),
    ("pe", 15, "2", True), ("pe", 15, "2.0", True), ("pe", 15, "2.00", True),
    ("pe", 15, "3", False), ("pe", 15, "2 ㎥", False),
    ("pe", 17, "250", True), ("pe", 17, "250 ℃", True), ("pe", 17, "250C", True),
    ("pe", 17, "250 ㎩", False), ("pe", 17, "2500", False),
    ("pe", 19, "9.2", True), ("pe", 19, "9.2 m", True), ("pe", 19, "9.2 ㎜", False),
    ("pe", 22, "1.702", True), ("pe", 22, "1.702 ㎥/s", True), ("pe", 22, "1.702m3/s", True),
    ("pe", 22, "1.7", False), ("pe", 22, "-1.702", False), ("pe", 22, "1.702/2", False),
    ("pe", 22, "1.702 m", False),
    ("pe", 25, "31", True), ("pe", 25, "31 m", True), ("pe", 25, "31m", True),
    ("pe", 25, "31 ㎩", False), ("pe", 25, "31 ㎡", False),
    ("pe", 27, "10", True), ("pe", 27, "10 %", True), ("pe", 27, "10%", True),
    ("pe", 27, "10kg", False), ("pe", 27, "10 N", False), ("pe", 27, "10/2", False),
    ("pe", 3, "급기송풍기", True), ("pe", 3, "송풍기", True), ("pe", 3, "배출송풍기", False),
    ("pe", 11, "공학적인 자료", True), ("pe", 11, "공학적 자료", True), ("pe", 11, "시험", False),
]


def serve(ctx, root: pathlib.Path, blocked: list, writes: list):
    def handler(route, request):
        url = request.url
        if not url.startswith(ORIGIN):
            blocked.append(url)
            if request.method != "GET":
                writes.append(f"{request.method} {url}")
            return route.abort()
        rel = urlparse(url).path.lstrip("/") or "index.html"
        path = (root / rel).resolve()
        if not str(path).startswith(str(root.resolve())) or not path.is_file():
            return route.fulfill(status=404, body="not found")
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix == ".js":
            ctype = "application/javascript"
        if path.suffix == ".json":
            ctype = "application/json"
        route.fulfill(status=200, body=path.read_bytes(), headers={"content-type": ctype + "; charset=utf-8"})

    ctx.route("**/*", handler)


def run(root: pathlib.Path, cases):
    out = []
    blocked = []
    writes = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context()
        ctx.add_init_script("localStorage.setItem('fxAuth.v1', %s)" % json.dumps(AUTH_TOKEN))
        serve(ctx, root, blocked, writes)
        for page_name in ("index", "pe"):
            pg = ctx.new_page()
            pg.goto(f"{ORIGIN}/{page_name}.html", wait_until="load")
            pg.wait_for_timeout(800)
            # 서버 동기화를 끊어 두면 앱이 첫 렌더를 기다리므로, 앱이 쓰는 같은 함수를 한 번 불러 그린다.
            n = pg.evaluate("(() => { if (!document.querySelectorAll('#questionsWrap .card').length) renderQuestions();"
                            " return document.querySelectorAll('#questionsWrap .card').length; })()")
            assert n >= 30, f"{page_name}: 카드 {n}장"
            got = sorted({c[1] for c in cases if c[0] == page_name})
            for qid in got:
                vals = [c for c in cases if c[0] == page_name and c[1] == qid]
                res = pg.evaluate(
                    "([qid, vals]) => { const q = QUESTIONS.find(x => String(x.id) === String(qid));"
                    " return vals.map(v => isBlankAnswer(q, v)); }",
                    [qid, [c[2] for c in vals]],
                )
                for (c, r) in zip(vals, res):
                    out.append({"page": page_name, "qid": qid, "input": c[2],
                                "expect": c[3], "got": bool(r), "pass": bool(r) == c[3]})
            pg.close()
        b.close()
    return out, blocked, writes


def ui_check(root: pathlib.Path):
    """실제 화면 경로(입력 → 제출하고 채점하기 → 카드 초록/빨강)로 확인하는 사례."""
    cases = [("index", 6, "12.5", True), ("index", 6, "-12.5", False), ("index", 6, "12.5 m", False),
             ("index", 22, ".058 m3/s", True), ("pe", 22, "1.702/2", False), ("pe", 27, "10kg", False),
             ("pe", 24, None, None), ("pe", 22, "1.702", True)]
    rows = []
    blocked = []
    writes = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context()
        ctx.add_init_script("localStorage.setItem('fxAuth.v1', %s)" % json.dumps(AUTH_TOKEN))
        serve(ctx, root, blocked, writes)
        for (page_name, qid, val, expect) in cases:
            if val is None:
                continue
            pg = ctx.new_page()
            pg.goto(f"{ORIGIN}/{page_name}.html", wait_until="load")
            pg.wait_for_timeout(800)
            pg.click("#startBtn")   # 실제 사용자 경로: 15분 시험 시작하기 → 문제 화면
            pg.wait_for_selector(f"#ans-{qid}", state="visible")
            pg.fill(f"#ans-{qid}", val)
            pg.click("#submitBtn")
            pg.wait_for_timeout(300)
            cls = pg.evaluate(f"document.getElementById('q-card-{qid}').className")
            ok = "correct" in cls.split() and "wrong" not in cls.split()
            card_text = pg.evaluate(f"document.getElementById('q-card-{qid}').innerText.slice(0,80)")
            rows.append({"page": page_name, "qid": qid, "input": val, "expect": expect,
                         "card_class": cls, "ui_correct": ok, "pass": ok == expect,
                         "card_text": card_text})
            pg.close()
        b.close()
    return rows, blocked, writes


def leak_check(root: pathlib.Path):
    """P1: 화 Q25 라벨·지문이 채점 전 화면에서 정답 낱말을 미리 알려 주지 않는지."""
    blocked, writes = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context()
        ctx.add_init_script("localStorage.setItem('fxAuth.v1', %s)" % json.dumps(AUTH_TOKEN))
        serve(ctx, root, blocked, writes)
        pg = ctx.new_page()
        pg.goto(f"{ORIGIN}/index.html", wait_until="load")
        pg.wait_for_timeout(800)
        pg.click("#startBtn")
        pg.wait_for_selector("#q-card-25", state="visible")
        text = pg.evaluate("document.getElementById('q-card-25').innerText")
        b.close()
    leak = [w for w in ("풍량조절", "풍량") if w in text]
    return {"card25_before_grading": text, "leaked_words": leak, "pass": not leak}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--json", default="")
    ap.add_argument("--ui", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    rows, blocked, writes = run(root, CASES)
    bad = [r for r in rows if not r["pass"]]
    print(f"== 함수 직접 호출: {len(rows)}건 중 실패 {len(bad)}건 · 막은 외부 요청 {len(blocked)}건(쓰기 시도 {len(writes)}건 — 모두 차단)")
    for r in bad:
        print(f"  FAIL {r['page']} Q{r['qid']} {r['input']!r} 기대 {r['expect']} 실제 {r['got']}")
    payload = {"root": str(root), "function_cases": rows,
               "blocked_requests": len(blocked), "write_attempts": writes}
    if args.ui:
        ui, blocked2, writes2 = ui_check(root)
        ubad = [r for r in ui if not r["pass"]]
        print(f"== 화면 경로: {len(ui)}건 중 실패 {len(ubad)}건 · 막은 외부 요청 {len(blocked2)}건(쓰기 시도 {len(writes2)}건 — 모두 차단)")
        for r in ubad:
            print(f"  FAIL {r['page']} Q{r['qid']} {r['input']!r} 기대 {r['expect']} 카드 {r['card_class']}")
        leak = leak_check(root)
        print(f"== P1 라벨·지문 노출 검사: {'통과' if leak['pass'] else '실패 — ' + ','.join(leak['leaked_words'])}")
        print("   Q25 채점 전 카드:", leak["card25_before_grading"].replace("\n", " / "))
        payload["ui_cases"] = ui
        payload["ui_blocked_requests"] = len(blocked2)
        payload["ui_write_attempts"] = writes2
        payload["q25_pregrade"] = leak
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(payload, ensure_ascii=False, indent=1))
        print("saved", args.json)
    ok_all = not bad and (not args.ui or (not ubad and leak["pass"]))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
