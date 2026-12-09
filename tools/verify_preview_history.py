#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""예습 웹툰(preview-private.html) 뒤로가기 히스토리 검증 — 2026-12-09 8차 · 9차 추가

확인하는 것
  1) 홈 → 예습 웹툰(오늘=수요일 목록) → 작품 카드(19층 밀실) → 회차 보기
     에서 뒤로가기를 누르면  작품 회차 목록 → 수요일 목록 → 홈  순서로 돌아온다.
  2) ?ep= 로 바로 들어온 경우에도  ☰ 회차 목록 → 다른 회차 → 뒤로 → 목록 → 뒤로 → 이전 회차.
  3) 상단 정리 — .pagenav-sub(공개 사이트 링크)는 헤더에서 사라져 맨 아래 접이식
     ⚙ 관리·보조 링크 안에 있고, 목록 화면에서는 관리 줄(#pvToolbar)이 숨는다.
  4) 9차 — 상단 요일 탭은 월~일 7개만. 🧪 시안은 맨 아래 ⚙ 안의 버튼으로 들어가고
     뒤로가기로 보던 화면에 돌아온다.
  5) 9차 — ↕ 버튼(↓ 맨 아래·↑ 맨 위). ↓ 를 누르면 문서 최하단까지 간다.
  6) 9차 — 컷 사이에 인라인 카드가 없고, 회차 맨 아래 「📚 이 화 시험포인트 · 비교표 모음」
     한자리에 모인다(표 중복은 한 번만).
  7) 9차 — 「📚 날짜별 시험포인트」 시트가 12-09·12-10 회차를 날짜별·편별로 읽어 보여 주고,
     ✕·뒤로가기로 닫히며, 「그 컷 →」으로 그 회차 그 컷까지 간다.
  8) 9차 — 회차 맨 아래 💬 댓글 — BEST 뱃지 3개 + 전체 10개, 없으면 안내 문구.
  9) 스크린샷 — 상단(목록·작품 보기)·아래 접이식 영역·모음·댓글·날짜별 시트를 파일로 남긴다.

    python3 tools/verify_preview_history.py

모든 검증은 로컬(http.server)에서 돌고, GitHub API 는 이 작업실의
fire-study-private 폴더를 그대로 돌려주는 가짜 라우트로 물린다.
"""
import json
import mimetypes
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]          # work/fire-quiz
PRIVATE = ROOT.parent / "fire-study-private"
PORT = 8794
SHOT_DIR = ROOT.parent / "tmp-1209-hist" / "shots"
LIVE = "--live" in sys.argv    # 라이브(GitHub Pages) 검증 — API 는 그대로 가짜로 물린다
BASE = "https://insuyun0731.github.io/fire-quiz" if LIVE else "http://127.0.0.1:%d" % PORT

# 이 작업실(헤드리스 컨테이너)에는 크로미움 시스템 라이브러리가 없다 —
# 필요한 so 만 따로 받아 둔 폴더가 있으면 LD_LIBRARY_PATH 로 껴 준다.
for _cand in (os.environ.get("FX_CHROMIUM_LIBS"),
              str(ROOT.parent / "tmp-1209-hist" / "pklibs" / "usr" / "lib" / "x86_64-linux-gnu")):
    if _cand and list(Path(_cand).glob("libnspr4.so*")):
        _old = os.environ.get("LD_LIBRARY_PATH")
        os.environ["LD_LIBRARY_PATH"] = _cand + ((":" + _old) if _old else "")
        break

AUTH_JS = (
    "localStorage.setItem('fx_private_gh_token','github_pat_test');"
    "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,"
    "h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',"
    "exp:Date.now()+86400000}));"
)


def serve():
    return subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
        cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def mime_of(path: Path) -> str:
    if path.suffix.lower() == ".json":
        return "application/json"
    guess, _ = mimetypes.guess_type(path.name)
    return guess or "application/octet-stream"


def route_api(page):
    def handler(url):
        path = unquote(url.split("/contents/", 1)[1].split("?", 1)[0])
        target = PRIVATE / path
        if target.is_file():
            return {"status": 200, "content_type": mime_of(target), "body": target.read_bytes()}
        if target.is_dir():
            base = path if path.startswith("webtoons/") else "webtoons/" + path
            files = [{"path": f"{base}/{p.name}", "sha": "sha-" + p.name, "type": "file"}
                     for p in sorted(target.iterdir()) if p.is_file()]
            return {"status": 200, "content_type": "application/json",
                    "body": json.dumps(files).encode()}
        return {"status": 404, "content_type": "application/json",
                "body": b'{"message":"Not Found"}'}

    def on_route(route):
        url = route.request.url
        if "api.github.com" not in url:
            return route.abort()
        if "/contents/" not in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps({"full_name": "insuyun0731/fire-study-private",
                                                  "private": True}).encode())
        try:
            route.fulfill(**handler(url))
        except Exception as e:  # noqa: BLE001
            route.fulfill(status=500, body=str(e).encode())

    page.route("**/api.github.com/**", on_route)


def vis(page, sel):
    el = page.query_selector(sel)
    if not el:
        return False
    return page.eval_on_selector(sel, "n => !(n.hidden || getComputedStyle(n).display === 'none')")


def txt(page, sel):
    el = page.query_selector(sel)
    return el.inner_text().strip() if el else ""


def main():
    from playwright.sync_api import sync_playwright

    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    srv = None if LIVE else serve()
    if srv:
        time.sleep(1.0)
    fails = []

    def check(name, cond, extra=""):
        print(("PASS  " if cond else "FAIL  ") + name + (("  " + str(extra)) if (extra and not cond) else ""))
        if not cond:
            fails.append(name)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 420, "height": 900})
            ctx.add_init_script(AUTH_JS)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            route_api(page)

            # ── 1) 홈에서 예습 웹툰으로 (히스토리 한 칸)
            page.goto(f"{BASE}/home.html", wait_until="load")
            page.wait_for_timeout(1200)
            page.click('a.nav-badge[href="preview-private.html"]')
            page.wait_for_selector("#pvListUl li", timeout=15000)
            page.wait_for_timeout(1500)
            check("진입: 오늘(수) 요일 목록", "수요일 작품" in txt(page, "#pvListHead"), txt(page, "#pvListHead"))
            check("진입: 작품 카드 2개", page.eval_on_selector("#pvListUl", "n => n.querySelectorAll('[data-series]').length") == 2)
            check("진입: 주소에 list=1 · day=wed", "list=1" in page.url and "day=wed" in page.url, page.url)

            # ── 2) 상단 정리 — 관리 줄 숨김, 공개 사이트 링크는 맨 아래
            check("목록: 관리 줄(#pvToolbar) 숨김", not vis(page, "#pvToolbar"))
            check("목록: ☰ 회차 목록 버튼 안 보임", not vis(page, "#pvListBtn"))
            check("목록: 검색창 보임", vis(page, "#pvListQ"))
            check("헤더에 .pagenav-sub 없음", page.evaluate("() => !document.querySelector('.topbar .pagenav-sub')"))
            check("맨 아래 푸터에 .pagenav-sub 있음", page.evaluate("() => !!document.querySelector('footer.pv-foot .pagenav-sub')"))
            # 9차 — 상단 탭은 월~일 7개만 (🧪 시안은 ⚙ 안으로)
            tabs = page.eval_on_selector_all("#pvTabs button", "ns => ns.map(n => n.textContent.trim())")
            check("상단 탭: 월~일 7개만", tabs == ["월", "화", "수", "목", "금", "토", "일"], tabs)
            check("상단 탭: 🧪 없음", "🧪" not in page.eval_on_selector("#pvTabs", "n => n.innerHTML"))
            check("⚙ 안에 🧪 시안 버튼", page.query_selector("#pvAdmin #pvPilotBtn") is not None)
            boxes = page.evaluate("""() => {
                const t = document.querySelector('#pvTabs').getBoundingClientRect();
                const q = document.querySelector('#pvListQ').closest('.fx5-search').getBoundingClientRect();
                return {tabsBottom: t.bottom, searchTop: q.top};
            }""")
            check("요일 탭 바로 아래에 검색창", 0 <= boxes["searchTop"] - boxes["tabsBottom"] < 90, boxes)

            page.screenshot(path=str(SHOT_DIR / "1-list-top.png"))

            # ── 3) 작품 카드 → 회차 클릭
            page.click('[data-series="wed-a"]')
            page.wait_for_timeout(900)
            check("작품 카드: 19층 밀실 회차 목록", "19층 밀실" in txt(page, "#pvListHead"), txt(page, "#pvListHead"))
            check("작품 카드: 주소 series=wed-a", "series=wed-a" in page.url, page.url)
            rows = page.eval_on_selector("#pvListUl", "n => Array.from(n.querySelectorAll('a[data-ep]')).map(a => a.getAttribute('data-ep'))")
            check("작품 카드: 회차 줄 있음", len(rows) > 0, rows)
            page.screenshot(path=str(SHOT_DIR / "2-series-list.png"))

            page.click(f'#pvListUl a[data-ep="{rows[0]}"]')
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(1200)
            check("회차 보기: 주소 ep=", "ep=" in page.url, page.url)
            check("회차 보기: 관리 줄 보임 · 버튼은 📚·☰ 둘", vis(page, "#pvToolbar") and vis(page, "#pvListBtn")
                  and page.eval_on_selector("#pvToolbar", "n => n.querySelectorAll('button').length") == 2
                  and page.query_selector("#pvExamBtn") is not None)
            check("회차 보기: 옛 관리 버튼 상단에 없음",
                  page.evaluate("() => !document.querySelector('.topbar #pvReload, .topbar #pvDisconnect')"))
            page.screenshot(path=str(SHOT_DIR / "3-viewer-top.png"))

            # ── 3-1) 9차 — 컷 사이 인라인 카드 없음 · 회차 끝 모음 · 댓글 · ↓ 버튼
            n_inline = page.eval_on_selector("#pvStory", "n => n.querySelectorAll('.wt-cmp, .wt-exam, .wt-extra').length")
            check("컷 사이 인라인 카드 없음", n_inline == 0, n_inline)
            coll = page.evaluate("""() => {
                const c = document.querySelector('#pvCollect');
                if (!c) return null;
                return { items: c.querySelectorAll('.pv-collect-item').length,
                         cmps: c.querySelectorAll('.wt-cmp').length,
                         head: (c.querySelector('.pv-collect-h') || {}).innerText || '' };
            }""")
            check("회차 끝: 📚 시험포인트 모음", bool(coll) and coll["items"] >= 5, coll)
            check("회차 끝: 비교표 카드 포함", bool(coll) and coll["cmps"] >= 1, coll)
            check("회차 끝: 모음 제목", bool(coll) and "이 화 시험포인트" in coll["head"], coll)
            check("모음: 같은 표 중복 표시", page.evaluate(
                "() => /같은 표가 컷/.test(document.querySelector('#pvCollect').innerText)"))
            cm = page.evaluate("""() => {
                const c = document.querySelector('#pvComment');
                if (!c) return null;
                const t = c.querySelector('.pv-cm-text');
                return { items: c.querySelectorAll('.pv-cm-item').length,
                         best: c.querySelectorAll('.pv-cm-best').length,
                         re: c.querySelectorAll('.pv-cm-re').length,
                         head: (c.querySelector('.pv-cm-h') || {}).innerText || '',
                         text: t ? t.innerText.trim() : '' };
            }""")
            check("댓글: BEST 3개", bool(cm) and cm["best"] == 3, cm)
            check("댓글: 전체 8개 이상", bool(cm) and cm["items"] >= 8, cm)
            check("댓글: 대댓글 있음", bool(cm) and cm["re"] >= 3, cm)
            check("댓글: 본문 렌더", bool(cm) and len(cm["text"]) > 10, cm)
            check("댓글: 머리글", bool(cm) and "베스트 댓글" in cm["head"] and "전체 댓글" in cm["head"], cm)
            check("↓ 버튼 있음", page.query_selector("#pvGoBottom") is not None)
            page.evaluate("() => window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            page.click("#pvGoBottom")
            page.wait_for_timeout(2600)
            pos = page.evaluate("""() => ({ y: Math.round(window.scrollY),
                max: Math.round(document.documentElement.scrollHeight - window.innerHeight) })""")
            check("↓: 문서 최하단까지 스크롤", pos["max"] - pos["y"] <= 4, pos)
            page.evaluate("() => document.querySelector('#pvComment').scrollIntoView({block:'start'})")
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT_DIR / "3a-comments.png"))
            page.evaluate("() => document.querySelector('#pvCollect').scrollIntoView({block:'start'})")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOT_DIR / "3b-collect.png"))
            page.evaluate("() => window.scrollTo(0, 0)")
            page.wait_for_timeout(300)

            # ── 4) 뒤로가기 1 → 작품 회차 목록
            page.go_back(wait_until="load")
            page.wait_for_timeout(900)
            check("뒤로1: 작품 회차 목록", vis(page, "#pvList") and "19층 밀실" in txt(page, "#pvListHead"),
                  txt(page, "#pvListHead"))
            check("뒤로1: 주소 series=wed-a&list=1", "series=wed-a" in page.url and "list=1" in page.url, page.url)
            check("뒤로1: 스토리 숨김", not vis(page, "#pvStory"))

            # ── 5) 뒤로가기 2 → 수요일 요일 목록
            page.go_back(wait_until="load")
            page.wait_for_timeout(800)
            check("뒤로2: 수요일 작품 목록", "수요일 작품" in txt(page, "#pvListHead") and "series=" not in page.url,
                  (txt(page, "#pvListHead"), page.url))
            n_cards = page.eval_on_selector("#pvListUl", "n => n.querySelectorAll('[data-series]').length")
            check("뒤로2: 작품 카드 2개", n_cards == 2, n_cards)
            page.screenshot(path=str(SHOT_DIR / "4-back-to-day.png"))

            # ── 5-1) 앞으로가기 — 쌓아 둔 칸을 그대로 다시 연다
            page.go_forward(wait_until="load")
            page.wait_for_timeout(700)
            check("앞으로1: 작품 회차 목록", vis(page, "#pvList") and "series=wed-a" in page.url, page.url)
            page.go_forward(wait_until="load")
            page.wait_for_timeout(1200)
            check("앞으로2: 회차 보기", vis(page, "#pvStory") and "ep=" in page.url, page.url)
            page.go_back(wait_until="load")
            page.wait_for_timeout(600)
            page.go_back(wait_until="load")
            page.wait_for_timeout(600)
            check("되돌아오기: 수요일 목록", "수요일 작품" in txt(page, "#pvListHead"), txt(page, "#pvListHead"))

            # ── 6) 뒤로가기 3 → 진입 전 페이지(홈)
            page.go_back(wait_until="load")
            page.wait_for_timeout(700)
            check("뒤로3: 진입 전 페이지(홈)", page.url.rstrip("/").endswith("home.html"), page.url)

            # ── 7) ?ep= 직접 진입 — 목록/이전 회차로 자연스럽게 (본편 회차)
            page.goto(f"{BASE}/preview-private.html?ep=2026-12-09-serial-a", wait_until="load")
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(1200)
            ep1 = "2026-12-09-serial-a"
            check("직접 진입: 회차 열림", ep1 in page.url and vis(page, "#pvStory"), page.url)
            page.click("#pvListBtn")
            page.wait_for_timeout(900)
            check("직접 진입: ☰ 목록 열림", vis(page, "#pvList") and "list=1" in page.url, page.url)
            check("직접 진입: 작품 컨텍스트 유지", "series=wed-a" in page.url and "tab=pilot" not in page.url, page.url)
            # 시안 탭으로 옮겨 다른 회차 열기 — 다단계 뒤로가기 확인 (9차: 상단 → ⚙ 안 버튼)
            page.evaluate("() => { document.querySelector('#pvAdmin').open = true; }")
            page.wait_for_timeout(200)
            page.click("#pvPilotBtn")
            page.wait_for_timeout(1000)
            check("시안: 목록 열림 · 주소 tab=pilot", vis(page, "#pvList") and "tab=pilot" in page.url, page.url)
            check("시안: 머리말 시안", "시안" in txt(page, "#pvListHead"), txt(page, "#pvListHead"))
            check("시안: ⚙ 접힘", page.evaluate("() => !document.querySelector('#pvAdmin').open"))
            tabs2 = page.eval_on_selector_all("#pvTabs button", "ns => ns.map(n => n.textContent.trim())")
            check("시안: 상단 탭도 7개만", tabs2 == ["월", "화", "수", "목", "금", "토", "일"], tabs2)
            rows2 = page.eval_on_selector("#pvListUl", "n => Array.from(n.querySelectorAll('a[data-ep]')).map(a => a.getAttribute('data-ep'))")
            check("시안 탭: 회차 줄 있음", len(rows2) > 0, rows2[:3])
            page.screenshot(path=str(SHOT_DIR / "7-pilot-list.png"))
            page.click(f'#pvListUl a[data-ep="{rows2[0]}"]')
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(1000)
            check("다른 회차 열림", rows2[0] in page.url, page.url)
            page.go_back(wait_until="load")
            page.wait_for_timeout(900)
            check("뒤로1: 시안 목록", vis(page, "#pvList") and "tab=pilot" in page.url, page.url)
            page.go_back(wait_until="load")
            page.wait_for_timeout(900)
            check("뒤로2: 작품 회차 목록", vis(page, "#pvList") and "series=wed-a" in page.url, page.url)
            page.go_back(wait_until="load")
            page.wait_for_timeout(900)
            check("뒤로3: 처음 회차로", ep1 in page.url and vis(page, "#pvStory"), page.url)

            # ── 8) 맨 아래 접이식 관리 영역 — 기능 살아 있음
            page.evaluate("() => { const d = document.querySelector('#pvAdmin'); d.open = true; d.scrollIntoView({block:'center'}); }")
            page.wait_for_timeout(500)
            check("관리 영역: 새로고침 버튼", page.query_selector("#pvAdmin #pvReload") is not None)
            check("관리 영역: 그림 새로고침 버튼", page.query_selector("#pvAdmin #pvClear") is not None)
            check("관리 영역: 연결 해제 버튼", page.query_selector("#pvAdmin #pvDisconnect") is not None)
            links = page.eval_on_selector_all("#pvAdmin .pagenav-sub a", "ns => ns.map(n => n.textContent.trim())")
            print("   푸터 링크:", links)
            check("관리 영역: 공개 사이트 링크 3개(주입 포함)", len(links) >= 3, links)
            page.query_selector("footer.pv-foot").screenshot(path=str(SHOT_DIR / "5-admin-open.png"))

            # ── 9) 목록 화면 스크린샷(다크 모드 포함)
            page.evaluate("() => { document.querySelector('#pvAdmin').open = false; }")
            page.goto(f"{BASE}/preview-private.html", wait_until="load")
            page.wait_for_selector("#pvListUl li", timeout=15000)
            page.wait_for_timeout(1200)
            page.evaluate("() => { document.documentElement.dataset.theme = 'dark'; }")
            page.wait_for_timeout(300)
            page.screenshot(path=str(SHOT_DIR / "6-list-top-dark.png"))

            # ── 10) 9차 — 📚 날짜별 시험포인트 시트
            page.evaluate("() => { document.documentElement.dataset.theme = 'light'; }")
            page.goto(f"{BASE}/preview-private.html?ep=2026-12-09-serial-a", wait_until="load")
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(1200)
            page.click("#pvExamBtn")
            page.wait_for_timeout(2600)
            check("시트: 열림 · 주소 exam=1", vis(page, "#pvExamSheet") and "exam=1" in page.url, page.url)
            grp = page.evaluate("""() => Array.from(document.querySelectorAll('.pv-dg')).map(g => ({
                date: g.getAttribute('data-exam-date'),
                eps: g.querySelectorAll('.pv-ep').length,
                rows: g.querySelectorAll('.pv-ep-li').length,
                head: (g.querySelector('.pv-dg-h') || {}).innerText || '' }))""")
            print("   날짜 묶음:", grp)
            check("시트: 날짜 묶음 2개", len(grp) == 2, grp)
            check("시트: 12-10·12-09 순서", [g["date"] for g in grp] == ["2026-12-10", "2026-12-09"], grp)
            check("시트: 회차 4편", sum(g["eps"] for g in grp) == 4, grp)
            check("시트: 날짜·편 머리글", "12월 10일 (목)" in grp[0]["head"] and "12월 9일 (수)" in grp[1]["head"], grp)
            check("시트: 회차별 시험포인트 줄", grp[0]["rows"] >= 4 and grp[1]["rows"] >= 4, grp)
            check("시트: 비교표·도해 접힘 있음",
                  page.eval_on_selector_all("#pvExamBody .pv-ep-more", "ns => ns.length") >= 3)
            page.screenshot(path=str(SHOT_DIR / "8-exam-sheet.png"))
            page.click("#pvExamClose")
            page.wait_for_timeout(900)
            check("시트: ✕ 로 닫힘", not vis(page, "#pvExamSheet") and "exam=1" not in page.url, page.url)
            page.click("#pvExamBtn")
            page.wait_for_timeout(900)
            check("시트: 다시 열기", vis(page, "#pvExamSheet"))
            page.go_back(wait_until="load")
            page.wait_for_timeout(900)
            check("시트: 뒤로가기로 닫힘", not vis(page, "#pvExamSheet") and "exam=1" not in page.url, page.url)
            check("시트: 닫혀도 회차는 그대로", vis(page, "#pvStory") and "ep=2026-12-09-serial-a" in page.url, page.url)
            # 「그 컷 →」 — 12-10 B회차 컷으로
            page.click("#pvExamBtn")
            page.wait_for_timeout(2600)
            jb = page.query_selector('[data-exam-ep="2026-12-10-serial-b"] .pv-ep-jump')
            check("시트: 그 컷 버튼", jb is not None)
            target = jb.get_attribute("data-exam-jump") if jb else ""
            jb.click()
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(2600)
            check("시트→컷: 그 회차 열림", "ep=2026-12-10-serial-b" in page.url and vis(page, "#pvStory"), page.url)
            check("시트→컷: 시트 닫힘", not vis(page, "#pvExamSheet"))
            landed = page.evaluate("""(id) => { const t = document.getElementById(id);
                return t ? Math.round(t.getBoundingClientRect().top) : null; }""", (target or "|").split("|")[1])
            check("시트→컷: 그 컷 자리로 이동", landed is not None and abs(landed) <= 8, landed)
            page.screenshot(path=str(SHOT_DIR / "9-sheet-jump.png"))
            page.go_back(wait_until="load")
            page.wait_for_timeout(1000)
            check("시트→컷: 뒤로가면 모음으로", vis(page, "#pvExamSheet"), page.url)
            page.click("#pvExamClose")
            page.wait_for_timeout(800)

            # ── 11) 9차 — 댓글 없는 회차는 안내 문구
            page.goto(f"{BASE}/preview-private.html?ep=2026-12-10-serial-a", wait_until="load")
            page.wait_for_selector("#pvStory section.wt-page", timeout=20000)
            page.wait_for_timeout(1200)
            check("댓글 없음: 안내 문구", page.evaluate(
                "() => { const n = document.querySelector('#pvComment .pv-cm-none'); return !!n && n.innerText.length > 5; }"))
            page.evaluate("() => document.querySelector('#pvComment').scrollIntoView({block:'start'})")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOT_DIR / "10-comments-empty.png"))

            check("스크립트 예외 없음", not errs, "; ".join(errs[:3]))
            browser.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)

    print("\n" + ("ALL PASS" if not fails else "FAILED: " + ", ".join(fails)))
    print("스크린샷:", SHOT_DIR)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
