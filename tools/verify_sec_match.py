#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""📚 해당 절 보기 — 문항 ↔ 교안 절 매칭 전수 검증 (Playwright)

    python3 tools/verify_sec_match.py --out /workspace/downloads/sec-match.json

하는 일
  1. work/fire-quiz 를 정적 서버로 띄운다(Range 지원).
  2. pe.html·index.html 을 연다. Supabase·GitHub 요청은 전부 막는다 —
     실제 payload(점수·오답 기록)를 건드리지 않기 위해서다.
  3. 오늘 회차: 시작 → 그냥 제출(전부 오답) → 문제 카드마다 [📚 해당 절 보기] 칩을 읽는다.
  4. 틀린 문제 탭: 과거 회차 오답 카드(11-28~12-07 아카이브 문항)를 localStorage 에 심고
     [📌 틀린 문제] 탭에서 같은 칩을 읽는다.
  5. 판정 — 교안이 있는 날짜(12-02~12-08) 문항은 그 날짜의 절만, 교안에 없는 날짜
     (11-27~12-01) 문항은 버튼 0개여야 한다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

# 이 환경의 헤드리스 Chromium 은 사용자 영역 라이브러리(/workspace/.libs)가 필요하다
_LIBS = "/workspace/.libs"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791
BASE = "http://127.0.0.1:%d/" % PORT
BLOCK = ("supabase.co", "api.github.com", "googleapis.com", "github.io")

SRV = r"""
import http.server, os, sys
ROOT, PORT = sys.argv[1], int(sys.argv[2])
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
"""


def sections_meta() -> dict:
    data = json.load(open(os.path.join(ROOT, "data", "study-sections.json"), encoding="utf-8"))
    by_round = {}
    nums = {}
    for r in data["rounds"]:
        by_round[r["round"]] = r
        for s in r["sections"]:
            nums[s["num"]] = {"round": r["round"], "title": s["title"], "label": r["label"]}
    return {"rounds": by_round, "nums": nums}


def src_round_of(q: dict) -> str:
    """문항이 어느 회차 자료인지 — ref 의 '복습 · … (11-29 오전 ::23 …)' 또는 오늘 회차."""
    m = re.search(r"\((\d{4}-\d{2}-\d{2})[^)]*?::", str(q.get("ref") or ""))
    return m.group(1) if m else ""


def collect(page, meta) -> list[dict]:
    """지금 DOM 에 붙은 [📚 해당 절 보기] 칩을 전부 읽는다."""
    rows = page.evaluate(
        """
        () => {
          const out = [];
          document.querySelectorAll('.ai-explain-slot[data-ai-q]').forEach(slot => {
            const qid = slot.getAttribute('data-ai-q') || '';
            const btn = slot.querySelector('.fx-sec-btn');
            const card = slot.closest('[id^="q-card-"], .rev-card, .wrong-card, .rev-item, li, article') || slot.parentElement;
            const numEl = card ? card.querySelector('.q-num, .rev-num') : null;
            const refEl = card ? card.querySelector('.q-ref') : null;
            out.push({
              qid,
              sec: btn ? (btn.getAttribute('data-sec-num') || '') : '',
              secTitle: btn ? (btn.getAttribute('title') || '') : '',
              cardNum: numEl ? String(numEl.textContent || '').trim() : '',
              cardRef: refEl ? String(refEl.textContent || '').trim() : '',
              hasSlot: true
            });
          });
          return out;
        }
        """
    )
    return rows


def block_routes(page):
    def handler(route):
        url = route.request.url
        if any(b in url for b in BLOCK):
            try:
                route.abort()
            except Exception:
                pass
        else:
            try:
                route.continue_()
            except Exception:
                pass

    page.route("**/*", handler)


# 오답 저장소 키는 페이지마다 다르다 — index 는 fire_quiz_wrong_v1, pe 는 fire_pe_wrong_v1
SEED_JS = """
([key, bank]) => {
  localStorage.setItem(key, JSON.stringify(bank));
}
"""


def wrong_key_of(page_name: str) -> str:
    return "fire_quiz_wrong_v1" if page_name == "index" else "fire_pe_wrong_v1"


def seed_bank(arch: list[dict]) -> list[dict]:
    return arch


def build_archive_items(limit_per_round=2) -> list[dict]:
    """아카이브 문항으로 과거 회차 오답 카드를 만든다 (교안 있음/없음 섞어서)."""
    items = []
    rounds = [
        ("2026-11-28 저녁", "pe", "2026-11-28-eve"),
        ("2026-11-29 오전", "pe", "2026-11-29-am"),
        ("2026-11-29 저녁", "pe", "2026-11-29-eve"),
        ("2026-11-30 오전", "pe", "2026-11-30-am"),
        ("2026-12-01 오후", "index", "2026-12-01-pm"),
        ("2026-12-02 오후", "index", "2026-12-02-pm"),
        ("2026-12-03 오후", "index", "2026-12-03-pm"),
        ("2026-12-04 오후", "index", "2026-12-04-pm"),
        ("2026-12-05 오후", "index", "2026-12-05-pm"),
        ("2026-12-06 오후", "index", "2026-12-06-pm"),
        ("2026-12-07 오후", "pe", "2026-12-07-pm"),
    ]
    pick_ids = {
        "2026-11-28-eve": [47],          # 위험물 지정수량
        "2026-11-29-am": [43, 45],       # 위험물 지정수량 · 제조소 허가
        "2026-11-29-eve": [22, 47],      # 감전 전류 경로 · 지정수량
        "2026-11-30-am": [17],           # (있으면 태양광)
        "2026-12-01-pm": [3, 7],
    }
    for label, page_name, key in rounds:
        path = os.path.join(ROOT, "archives", page_name, key + ".json")
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        qs = data.get("questions") or []
        want = pick_ids.get(key)
        chosen = [q for q in qs if (want is None or q.get("id") in want)]
        if want is None:
            # 회차별 대표 문항 — 앞·중간·뒤에서 하나씩
            idx = [0, len(chosen) // 2, len(chosen) - 1] if chosen else []
            chosen = [chosen[i] for i in idx if 0 <= i < len(chosen)]
        for q in chosen[:limit_per_round + 1]:
            items.append(
                {
                    "key": "%s::%s" % (label, q.get("id")),
                    "ts": int(time.time() * 1000),
                    "round": label,
                    "id": q.get("id"),
                    "ref": q.get("ref"),
                    "type": q.get("type"),
                    "prompt": q.get("prompt"),
                    "choices": q.get("choices"),
                    "answerIndex": q.get("answerIndex"),
                    "answers": q.get("answers"),
                    "explain": q.get("explain"),
                    "userAnswerText": "(미입력)",
                    "userAns": "",
                    "optionNotes": q.get("optionNotes"),
                    "wrongHints": q.get("wrongHints"),
                    "wrongDefaultHint": q.get("wrongDefaultHint"),
                }
            )
    return items


def auth_token() -> str:
    """화면 잠금(auth-gate.js)을 통과할 때 쓸 토큰 — 이 저장소의 PASS_HASH 를 그대로 쓴다.
    화면을 가리는 잠금일 뿐이라, 검수용 로컬 서버에서만 쓴다."""
    src = open(os.path.join(ROOT, "auth-gate.js"), encoding="utf-8").read()
    m = re.search(r'PASS_HASH:\s*"([0-9a-f]{64})"', src)
    return m.group(1) if m else ""


def run(page_name: str, meta: dict) -> dict:
    out = {"page": page_name, "today": [], "wrong": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 420, "height": 900})
        tok = auth_token()
        if tok:
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1',JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}))}catch(e){}" % tok
            )
        page = ctx.new_page()
        block_routes(page)

        url = BASE + page_name + ".html"
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(1200)

        # 오늘 회차 — 시작 → 그냥 제출
        try:
            page.click("#startBtn", timeout=5000)
            page.wait_for_timeout(400)
            page.click("#submitBtn", timeout=5000)
        except Exception as e:
            out["error"] = "submit: %s" % e
        page.wait_for_timeout(2500)
        out["today"] = collect(page, meta)

        # 문항 메타(프롬프트·ref) — window.QUESTIONS
        out["questions"] = page.evaluate(
            "() => (window.QUESTIONS || []).map(q => ({id: q.id, ref: q.ref, prompt: (q.prompt||'').slice(0,120), sec: q.studySection || null}))"
        )

        # 틀린 문제 탭 — 과거 회차 오답 카드
        bank = build_archive_items()
        page.evaluate(SEED_JS, [wrong_key_of(page_name), bank])
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        try:
            page.click("#tabReview", timeout=5000)
        except Exception as e:
            out["error_wrong"] = "tab: %s" % e
        page.wait_for_timeout(2500)
        out["wrong"] = collect(page, meta)
        out["bank"] = [{"key": b["key"], "ref": b["ref"], "prompt": (b["prompt"] or "")[:100]} for b in bank]

        ctx.close()
        browser.close()
    return out


def run_explicit(page_name: str, meta: dict) -> dict:
    """studySection 명시 매핑이 1순위로 동작하는지 — 내용과 무관한 문항에 절 번호만 적어 확인."""
    out = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 420, "height": 900})
        tok = auth_token()
        if tok:
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1',JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}))}catch(e){}" % tok
            )
        page = ctx.new_page()
        block_routes(page)
        page.goto(BASE + page_name + ".html", wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        base = {
            "round": "2026-12-08 오후",
            "ts": int(time.time() * 1000),
            "type": "choice",
            "choices": ["①", "②", "③", "④"],
            "answerIndex": 0,
            "userAnswerText": "(미입력)",
            "explain": "<div class='ex-lead'><span class='ex-answer'>①</span></div><p>해설</p>",
        }
        items = [
            dict(base, key="2026-12-08 오후::901", id=901, ref="위험물안전관리법 · 지정수량",
                 prompt="「위험물안전관리법 시행령」 별표 1에서 휘발유의 지정수량은 (  ) L이다.",
                 studySection="12.3"),
            dict(base, key="2026-12-08 오후::902", id=902, ref="위험물안전관리법 · 지정수량",
                 prompt="「위험물안전관리법 시행령」 별표 1에서 휘발유의 지정수량은 (  ) L이다.",
                 studySection="99.9"),
            dict(base, key="2026-12-08 오후::903", id=903, ref="분말소화설비 · 충전비의 정의",
                 prompt="분말소화설비에서 충전비를 바르게 설명한 것은?",
                 studySection=["11.8", "12.3"]),
        ]
        page.evaluate(SEED_JS, [wrong_key_of(page_name), items])
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("#tabReview")
        page.wait_for_timeout(2000)
        rows = page.evaluate(
            """
            () => Array.from(document.querySelectorAll('.ai-explain-slot[data-ai-q]')).map(s => ({
              qid: s.getAttribute('data-ai-q'),
              sec: s.querySelector('.fx-sec-btn') ? s.querySelector('.fx-sec-btn').getAttribute('data-sec-num') : ''
            }))
            """
        )
        for r in rows:
            if str(r["qid"]).endswith(("901", "902", "903")):
                out[r["qid"]] = r["sec"]
        ctx.close()
        browser.close()
    return out


def judge(res: dict, meta: dict) -> dict:
    nums = meta["nums"]
    covered_dates = {r["round"] for r in json.load(
        open(os.path.join(ROOT, "data", "study-sections.json"), encoding="utf-8"))["rounds"]}
    report = {"ok": [], "miss": [], "bad": []}

    def check(qid, ref, prompt, sec, where):
        src = src_round_of({"ref": ref}) or ""
        if where == "wrong":
            src = src  # ref 의 복습 표기 또는 bank round
        if sec:
            info = nums.get(sec)
            if not info:
                report["bad"].append({"qid": qid, "sec": sec, "why": "없는 절 번호", "ref": ref})
                return
            if src and info["round"] != src and src in covered_dates:
                report["bad"].append({"qid": qid, "sec": sec, "why": "다른 회차 절(%s ≠ %s)" % (info["round"], src), "ref": ref, "prompt": prompt})
                return
            if src and src not in covered_dates:
                report["bad"].append({"qid": qid, "sec": sec, "why": "교안 없는 회차(%s)에 버튼" % src, "ref": ref, "prompt": prompt, "title": info["title"]})
                return
            report["ok"].append({"qid": qid, "sec": sec, "round": info["round"], "title": info["title"], "ref": ref})
        else:
            if src and src in covered_dates:
                report["miss"].append({"qid": qid, "src": src, "ref": ref, "prompt": prompt})
            else:
                report["ok"].append({"qid": qid, "sec": "", "note": "교안 없음 → 버튼 미생성"})

    qmap = {str(q["id"]): q for q in res.get("questions", [])}
    for row in res["today"]:
        q = qmap.get(str(row["qid"])) or {}
        ref = row.get("cardRef") or q.get("ref") or ""
        check(row["qid"], ref, q.get("prompt", ""), row.get("sec", ""), "today")
    bank = {b["key"]: b for b in res.get("bank", [])}
    for row in res["wrong"]:
        b = bank.get(row["qid"]) or {}
        ref = b.get("ref") or row.get("cardRef") or ""
        sec = row.get("sec", "")
        info = nums.get(sec)
        check(row["qid"], ref, b.get("prompt", ""), sec, "wrong")
        if sec and info:
            # bank round 가 교안 회차면 그 회차 절이어야 한다
            m = re.match(r"(\d{4}-\d{2}-\d{2})", b.get("key", ""))
            if m and m.group(1) in covered_dates and info["round"] != m.group(1):
                report["bad"].append({"qid": row["qid"], "sec": sec, "why": "오답 카드 회차(%s)와 다른 절(%s)" % (m.group(1), info["round"]), "ref": ref})
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/workspace/downloads/sec-match.json")
    ap.add_argument("--page", default="all")
    args = ap.parse_args(argv)

    proc = subprocess.Popen([sys.executable, "-c", SRV, ROOT, str(PORT)])
    time.sleep(0.6)
    meta = sections_meta()
    pages = ["index", "pe"] if args.page == "all" else [args.page]
    result = {}
    try:
        for p in pages:
            res = run(p, meta)
            res["judge"] = judge(res, meta)
            result[p] = res
            j = res["judge"]
            print("== %s — 정상 %d · 누락 %d · 오배정 %d" % (p, len(j["ok"]), len(j["miss"]), len(j["bad"])))
            for b in j["bad"]:
                print("   ❌ %s → %s (%s) | %s" % (b["qid"], b["sec"], b["why"], b.get("ref", "")[:70]))
            for m in j["miss"]:
                print("   ⚠️  %s (교안 %s) 미생성 | %s" % (m["qid"], m["src"], m.get("ref", "")[:70]))
    finally:
        proc.terminate()
        time.sleep(0.3)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장", args.out)

    # studySection 명시 매핑 확인 (pe.html 한 장면)
    proc = subprocess.Popen([sys.executable, "-c", SRV, ROOT, str(PORT)])
    time.sleep(0.6)
    try:
        exp = run_explicit("pe", meta)
    except Exception as e:
        exp = {"error": str(e)}
    finally:
        proc.terminate()
    print("== studySection 명시 매핑", exp)
    print("   기대: 901→12.3(내용과 무관해도 명시 우선) · 902→''(없는 절이면 키워드로 되돌아가 매칭 실패) · 903→11.8(배열 첫 항목)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
