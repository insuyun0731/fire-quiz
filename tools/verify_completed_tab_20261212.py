#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🏁 완결 탭 검증 — 2026-12-12 윤인수 님 지시분

  python3 tools/verify_completed_tab_20261212.py

검사 항목 (하나라도 실패하면 exit 1)
  1  상단 탭 8개 — 월·화·수·목·금·토·일 + 🏁 완결
  2  완결로 옮긴 작품(금 A 지하 3층 탈출기 · 화 A 비상사태 · 목 B 특수팀 대리님 ·
     토 B 코드네임 제로)의 회차가 월~일 탭·본편 전체 목록에 서지 않는다
  3  그 요일 칸에는 '완결 · 완결 탭에서 다시 볼 수 있습니다' 카드가 서고,
     누르면 완결 탭으로 간다 (새 연재와 섞이지 않는다)
  4  완결 탭 — 네 작품 카드, 카드를 누르면 회차 목록(0화 + 연재분)
  5  검색은 완결 회차까지 찾고 🏁 완결 배지를 단다
  6  회차 본문에서는 좌우 스와이프가 잠긴다 (화가 넘어가지 않고 URL 그대로)
  7  목록의 요일 스와이프는 그대로 살아 있다 (월 → 화)
  8  390·360px 폭에서 가로 넘침 0 · visualViewport.scale = 1 · 스크립트 예외 0
  9  완결 폴더·그림은 그대로 보존 (지우거나 덮어쓰지 않았다)
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]          # work/fire-quiz
PRIVATE = ROOT.parent / "fire-study-private"
PORT = 8819
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"

_LIBDIR = "/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBDIR):
    os.environ["LD_LIBRARY_PATH"] = _LIBDIR + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

DONE_IDS = {
    "2026-12-09-intro-fri-a", "2026-12-11-serial-a",      # 금 A 『지하 3층 탈출기』
    "2026-12-09-intro-tue-a",                             # 화 A 『비상사태』
    "2026-12-09-intro-thu-b", "2026-12-10-serial-b",      # 목 B 『특수팀 대리님』
    "2026-12-09-intro-sat-b", "2026-12-12-serial-b",      # 토 B 『코드네임 제로』
}
DONE_TITLES = ["지하 3층 탈출기", "비상사태", "특수팀 대리님", "코드네임 제로"]

fails, oks = [], []
REQS = []          # 이 화면에서 브라우저가 요청한 URL (카드 그림 경로 확인용)


def ok(msg):
    oks.append(msg)
    print("  OK  " + msg)


def bad(msg):
    fails.append(msg)
    print("  X   " + msg)


def check(cond, msg, extra=""):
    if cond:
        ok(msg)
    else:
        bad(msg + (("  → " + str(extra)) if extra != "" else ""))
    return bool(cond)


check_bool = check


def serve():
    return subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
                            cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def route_api(page):
    """api.github.com → 로컬 fire-study-private 파일 (비공개 저장소 대체)"""
    def handler(url):
        path = unquote(url.split("/contents/", 1)[1].split("?", 1)[0])
        target = PRIVATE / path
        if target.is_file():
            ctype = "application/json" if path.endswith(".json") else "application/octet-stream"
            return {"status": 200, "content_type": ctype, "body": target.read_bytes()}
        if target.is_dir():
            base = "webtoons/" + path if not path.startswith("webtoons/") else path
            files = [{"path": f"{base}/{p.name}", "sha": "sha-" + p.name, "type": "file"}
                     for p in sorted(target.iterdir()) if p.is_file()]
            return {"status": 200, "content_type": "application/json", "body": json.dumps(files).encode()}
        return {"status": 404, "content_type": "application/json", "body": b'{"message":"Not Found"}'}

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


def new_page(browser, width=390, height=844):
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=3,
                              is_mobile=True, has_touch=True,
                              user_agent=("Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 "
                                          "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"))
    ctx.add_init_script(
        "localStorage.setItem('fx_private_gh_token','github_pat_test');"
        "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));" % PASS_HASH)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("request", lambda r: REQS.append(r.url))
    route_api(page)
    return ctx, page, errs


def swipe(page, x1, y1, x2, y2, steps=10, ms=140):
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart",
                                          "touchPoints": [{"x": x1, "y": y1, "id": 1}]})
    for i in range(1, steps + 1):
        page.wait_for_timeout(max(8, int(ms / steps)))
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                              "touchPoints": [{"x": x1 + (x2 - x1) * i / steps,
                                                               "y": y1 + (y2 - y1) * i / steps, "id": 1}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def list_ids(page):
    return page.eval_on_selector_all("#pvListUl [data-ep]",
                                     "ns => ns.map(n => n.getAttribute('data-ep'))")


def tab_labels(page):
    return page.eval_on_selector_all("#pvTabs button",
                                     "ns => ns.map(n => n.textContent.trim())")


def active_tab(page):
    return page.eval_on_selector_all("#pvTabs button.on",
                                     "ns => ns.map(n => n.textContent.trim())")


def goto(page, url):
    page.goto(url, wait_until="load", timeout=45000)
    page.wait_for_timeout(2600)


def main():
    from playwright.sync_api import sync_playwright

    # ── 9) 폴더·그림 보존 (git 기준 파일 수) ────────────────────────────
    print("\n[9] 완결 아카이브 보존")
    folders = ["2026-12-09-intro-fri-a", "2026-12-11-serial-a", "2026-12-09-intro-tue-a",
               "2026-12-09-intro-thu-b", "2026-12-10-serial-b",
               "2026-12-09-intro-sat-b", "2026-12-12-serial-b"]
    for f in folders:
        d = PRIVATE / "webtoons" / f
        n = len([p for p in d.glob("*")]) if d.is_dir() else 0
        check(n >= 2, f"폴더 보존: {f} ({n}개 파일)", n)

    srv = serve()
    time.sleep(1.0)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            # ── 1·2·3) 목록 — 탭 8개, 완결 회차 제외, 완결 칸 카드 ─────────
            print("\n[1] 상단 탭")
            ctx, page, errs = new_page(browser)
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=sat")
            labels = tab_labels(page)
            check(labels[:7] == ["월", "화", "수", "목", "금", "토", "일"], "요일 7개 순서 그대로", labels)
            check(len(labels) == 8 and labels[-1] == "완결", "옴에 🏁 완결 탭이 붙는다", labels)

            print("\n[3] 완결로 빠진 요일 칸 (12-12 신작이 들어온 자리)")
            # 12-12: 화 A·목 B·금 A 자리에 신작이 서서 완결 점프 카드 대신
            #        새 작품 카드 + 아래 한 줄 완결 안내가 선다 (토 B와 같은 모양).
            for day, old_title, new_title, new_key in [
                    ("fri", "지하 3층 탈출기", "스카이라인 119", "fri-a"),
                    ("tue", "비상사태", "하버 나이트", "tue-a"),
                    ("thu", "특수팀 대리님", "화이트 코드", "thu-b")]:
                goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day={day}")
                cards = page.eval_on_selector_all("#pvListUl .wt-work-btn",
                                                  "ns => ns.map(n => ({t: n.textContent.replace(/\\s+/g,' ').trim(),"
                                                  " series: n.getAttribute('data-series'), day: n.getAttribute('data-day'),"
                                                  " soon: n.classList.contains('is-soon')}))")
                jump = [c for c in cards if c["day"] == "done"]
                sep = page.eval_on_selector_all("#pvListUl .wt-list-sep", "ns => ns.map(n => n.textContent)")
                check(not jump, f"{day}: 새 작품이 들어와 완결 점프 카드는 서지 않는다", cards)
                check(any(c["series"] == new_key and new_title in c["t"] for c in cards),
                      f"{day}: 카드에 새 작품 『{new_title}』", cards)
                check(not any(old_title in c["t"] for c in cards), f"{day}: 옛 작품 카드 없음", cards)
                check(any(old_title in s and "완결" in s and "완결 탭" in s for s in sep),
                      f"{day}: 완결 『{old_title}』 안내줄", sep)

            print("\n[3-1] 토 — 새 토 B 『블랙 오딧』이 서고 완결 『코드네임 제로』는 빠진다")
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=sat")
            sat_cards = page.eval_on_selector_all("#pvListUl .wt-work-btn",
                                                  "ns => ns.map(n => ({t: n.textContent.replace(/\\s+/g,' ').trim(),"
                                                  " series: n.getAttribute('data-series'), day: n.getAttribute('data-day')}))")
            check(any(c["series"] == "sat-a" for c in sat_cards), "토 A 『옆집 연결음』 카드", sat_cards)
            check(any(c["series"] == "sat-b" and "블랙 오딧" in c["t"] for c in sat_cards),
                  "토 B 는 새 작품 『블랙 오딧』 카드", sat_cards)
            check(not any(c["day"] == "done" for c in sat_cards), "토 칸에 완결 점프 카드 없음(새 작품이 있음)", sat_cards)
            sat_sep = page.eval_on_selector_all("#pvListUl .wt-list-sep", "ns => ns.map(n => n.textContent)")
            check(any("코드네임 제로" in s and "완결" in s for s in sat_sep), "토: 완결 『코드네임 제로』 안내줄", sat_sep)

            print("\n[3-2] 신작 4편 — 작품명·장르·소개문·요일 카드 그림")
            NEW = [("tue", "tue-a", "하버 나이트", "해상 위험물 재난", "강해린"),
                   ("thu", "thu-b", "화이트 코드", "메디컬 방재 서스펜스", "윤서진"),
                   ("fri", "fri-a", "스카이라인 119", "초고층 재난 드라마", "한세아"),
                   ("sat", "sat-b", "블랙 오딧", "설비 감사 첩보 액션", "레이나")]
            # 새 context — 앞 구간이 받아 둔 카드 썸네일 캐시가 없어야 실제 요청 경로가 보인다
            ctx3, page3, errs3 = new_page(browser)
            for day, key, title, genre, lead in NEW:
                REQS.clear()
                goto(page3, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day={day}")
                page3.wait_for_timeout(700)
                card = page3.eval_on_selector_all(
                    "#pvListUl .wt-work-btn",
                    "ns => ns.map(n => n.textContent.replace(/\\s+/g,' ').trim())")
                check(any(title in c for c in card), f"{key}: 요일 카드 제목 『{title}』", card)
                asked = [u for u in REQS if f"webtoons/cards/{key}.jpg" in u]
                check(bool(asked), f"{key}: 요일 카드 그림은 webtoons/cards/{key}.jpg", [u.split('/contents/')[-1][:60] for u in REQS if 'api.github' in u][-4:])
                painted = page3.eval_on_selector_all(
                    "#pvListUl .wt-work-thumb",
                    "ns => ns.map(n => n.classList.contains('is-loaded') && !!n.querySelector('img'))")
                check(all(painted) and bool(painted), f"{key}: 요일 카드 그림이 실제로 그려진다", painted)
                # 작품 홈 머리 — 제목·장르·소개문(cast.md 기준)
                page3.click(f'#pvListUl [data-series="{key}"]')
                page3.wait_for_timeout(1200)
                home = page3.eval_on_selector("#pvSeriesHome", "n => n.textContent.replace(/\\s+/g,' ').trim()") \
                    if page3.query_selector("#pvSeriesHome") else ""
                check(title in home, f"{key}: 작품 홈 제목 『{title}』", home[:160])
                check(genre in home, f"{key}: 작품 홈 장르 '{genre}'", home[:200])
                check(lead in home, f"{key}: 소개문에 고정 팀({lead}) 반영", home[:240])
            # 소개문이 clamp(390px에서 7줄)에 잘려 문장이 끊기지 않는지 — 14종 전수
            print("\n[3-2b] 소개문 잘림 없음 (390px · 14종)")
            OVER = {"mon-a": "mon", "mon-b": "mon", "tue-a": "tue", "tue-b": "tue",
                    "wed-a": "wed", "wed-b": "wed", "thu-a": "thu", "thu-b": "thu",
                    "fri-a": "fri", "fri-b": "fri", "sat-a": "sat", "sat-b": "sat",
                    "sun-a": "sun", "sun-b": "sun"}
            for key, day in OVER.items():
                goto(page3, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day={day}")
                try:
                    page3.click(f'#pvListUl [data-series="{key}"]')
                except Exception:  # noqa: BLE001 — 카드가 없으면 다음 검사에서 걸린다
                    bad(f"{key}: 작품 카드를 찾지 못함")
                    continue
                page3.wait_for_timeout(800)
                box = page3.evaluate("""() => { const n = document.querySelector('.wt-sh-desc');
                  if (!n) return null;
                  return {sh: n.scrollHeight, ch: n.clientHeight, len: n.textContent.length}; }""")
                check(bool(box) and box["sh"] <= box["ch"] + 1,
                      f"{key}: 소개문이 잘리지 않고 전부 보인다", box)

            check(not errs3, "신작 4편 화면 예외 0", errs3[:2])
            ctx3.close()

            # ── 3-3) 전 작품 소개란 ↔ cast.md 전수 대조 ──────────────
            print("\n[3-3] 14종 소개란 ↔ cast.md 전수 대조 (2026-12-12 지시)")
            META_DIR = {
                "mon-a": "2026-12-09-intro-mon-a", "mon-b": "2026-12-09-intro-mon-b",
                "tue-a": "2026-12-12-intro-tue-a", "tue-b": "2026-12-09-intro-tue-b",
                "wed-a": "2026-12-09-intro-wed-a", "wed-b": "2026-12-09-intro-wed-b",
                "thu-a": "2026-12-09-intro-thu-a", "thu-b": "2026-12-12-intro-thu-b",
                "fri-a": "2026-12-12-intro-fri-a", "fri-b": "2026-12-09-intro-fri-b",
                "sat-a": "2026-12-09-intro-sat-a", "sat-b": "2026-12-12-intro-sat-b",
                "sun-a": "2026-12-09-intro-sun-a", "sun-b": "2026-12-09-intro-sun-b",
            }
            STALE = ["붕부", "흉터", "화상 자국", "피어싱", "눈 밑 점", "눈밀 점"]
            html = (ROOT / "preview-private.html").read_text(encoding="utf-8")
            for key, folder in META_DIR.items():
                m = re.search(r'"%s": \{ genre: "([^"]*)", desc: "(.*?)" \}' % re.escape(key), html, re.S)
                if not check_bool(m, f"{key}: SERIES_META 존재"):
                    continue
                desc = m.group(2)
                cast = (PRIVATE / "webtoons" / folder / "cast.md")
                rows = [l for l in cast.read_text(encoding="utf-8").splitlines()
                        if l.startswith("| ") and l.count("|") >= 5]
                names = []
                for r in rows:
                    n = r.split("|")[1].strip()
                    if n and n != "인물" and not set(n) <= set("-: "):
                        names.append(n)
                missing = [n for n in names if n not in desc]
                check(not missing, f"{key}: 소개문에 소속 인물 {len(names)}인 전원 반영", missing)
                stale = [w for w in STALE if w in desc]
                check(not stale, f"{key}: 옛 설정(붕부·흉터·피어싱·눈 주위 점) 없음", stale)

            print("\n[2] 월~일·본편 전체에 완결 회차가 서지 않는다")
            for day in ["mon", "tue", "wed", "thu", "fri", "sat", "sun", "all"]:
                goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day={day}")
                ids = set(list_ids(page))
                leaked = DONE_IDS & ids
                check(not leaked, f"{day} 탭: 완결 회차 0건", sorted(leaked))
            # 월 A 『심야 라이브!』는 활성 연재 그대로 — 완결 점프 카드가 없어야 한다
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=mon")
            mon_cards = page.eval_on_selector_all("#pvListUl .wt-work-btn",
                                                  "ns => ns.map(n => ({t: n.textContent.replace(/\\s+/g,' ').trim(),"
                                                  " series: n.getAttribute('data-series'), day: n.getAttribute('data-day')}))")
            check(any(c["series"] == "mon-a" for c in mon_cards),
                  "월 A 『심야 라이브!』는 활성 연재 카드로 남는다", mon_cards)
            check(not any(c["day"] == "done" for c in mon_cards), "월 칸에 완결 점프 카드 없음", mon_cards)

            # ── 4) 완결 탭 ────────────────────────────────────────────
            print("\n[4] 🏁 완결 탭")
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=done")
            check(active_tab(page) == ["완결"], "완결 탭이 켜진다", active_tab(page))
            dcards = page.eval_on_selector_all("#pvListUl .wt-work-btn",
                                               "ns => ns.map(n => ({t: n.textContent.replace(/\\s+/g,' ').trim(),"
                                               " series: n.getAttribute('data-series')}))")
            check(len(dcards) == 4, "완결 작품 카드 4장", dcards)
            for t in DONE_TITLES:
                check(any(t in c["t"] for c in dcards), f"완결 카드: 『{t}』", dcards)
            check(all("완결" in c["t"] for c in dcards), "완결 카드마다 🏁 완결 표시", dcards)

            satcard = next((c for c in dcards if "코드네임 제로" in c["t"]), None)
            check(bool(satcard), "코드네임 제로 카드 찾음", dcards)
            if satcard:
                page.click(f'#pvListUl [data-series="{satcard["series"]}"]')
                page.wait_for_timeout(900)
                rows = list_ids(page)
                check(rows == ["2026-12-09-intro-sat-b", "2026-12-12-serial-b"],
                      "코드네임 제로 회차 2편(0화 → 1화)", rows)
                head = page.eval_on_selector("#pvListHead", "n => n.textContent")
                check("완결" in head, "회차 목록 머리 '🏁 완결 회차'", head)
                home = page.eval_on_selector("#pvSeriesHome", "n => n.textContent.replace(/\\s+/g,' ').trim()")
                check("코드네임 제로" in home and "완결" in home, "작품 머리에 완결 표시", home)
                # 뒤로가기 — 완결 작품 목록 → 완결 카드
                page.go_back()
                page.wait_for_timeout(1200)
                check(active_tab(page) == ["완결"], "뒤로가기 → 완결 탭 유지", active_tab(page))
                nback = page.eval_on_selector_all("#pvListUl .wt-work-btn", "ns => ns.length")
                check(nback == 4, "뒤로가기 → 완결 작품 카드 4장", nback)

            # ── 5) 검색 ──────────────────────────────────────────────
            print("\n[5] 검색")
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=sat")
            page.fill("#pvListQ", "코드네임")
            page.wait_for_timeout(700)
            rows = list_ids(page)
            badges = page.eval_on_selector_all("#pvListUl .wt-li-badge.done", "ns => ns.length")
            check(sorted(rows) == ["2026-12-09-intro-sat-b", "2026-12-12-serial-b"], "검색: 완결 회차까지 찾는다", rows)
            check(badges == 2, "검색 결과에 🏁 완결 배지", badges)

            # ── 6) 회차 본문 좌우 스와이프 잠금 ────────────────────────
            print("\n[6] 본문 스와이프 잠금")
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?ep=2026-12-09-intro-sat-b")
            page.wait_for_timeout(1400)
            before = page.url
            check("ep=2026-12-09-intro-sat-b" in before, "0화 열림", before)
            swipe(page, 320, 600, 90, 600)
            page.wait_for_timeout(1200)
            check(page.url == before, "왼쪽 스와이프 — 다음 화로 가지 않는다", page.url)
            ep_now = page.evaluate("() => document.querySelector('#pvStory .wt-page') ? 1 : 0")
            check(ep_now == 1, "본문 그대로", ep_now)
            swipe(page, 80, 600, 320, 600)
            page.wait_for_timeout(1200)
            check(page.url == before, "오른쪽 스와이프 — 이전 화로 가지 않는다", page.url)
            ta = page.eval_on_selector("#pvStory", "n => getComputedStyle(n).touchAction")
            check("pan-y" in ta, "본문 touch-action: pan-y", ta)

            # ── 7) 목록 요일 스와이프는 유지 ──────────────────────────
            print("\n[7] 목록 요일 스와이프")
            goto(page, f"http://127.0.0.1:{PORT}/preview-private.html?list=1&day=mon")
            check(active_tab(page) == ["월"], "월 탭에서 시작", active_tab(page))
            swipe(page, 320, 700, 90, 700)
            page.wait_for_timeout(1400)
            check(active_tab(page) == ["화"], "왼쪽 스와이프 → 화 탭", active_tab(page))

            # ── 8) 폭 · 배율 · 예외 ──────────────────────────────────
            print("\n[8] 모바일 폭·배율")
            for w in (390, 360):
                ctx2, page2, errs2 = new_page(browser, width=w)
                goto(page2, f"http://127.0.0.1:{PORT}/preview-private.html?ep=2026-12-12-serial-a")
                page2.wait_for_timeout(1200)
                m = page2.evaluate("""() => {
                  const de = document.documentElement, vv = window.visualViewport;
                  const over = [];
                  document.querySelectorAll('*').forEach(n => {
                    if (n.closest('.pagenav, .fx-navbar')) return;   /* 탭 줄은 가로 스크롤이 설계 */
                    const r = n.getBoundingClientRect();
                    if (r.width > 0 && (r.right > de.clientWidth + 1.5 || r.left < -1.5)) over.push(n.tagName + '.' + n.className);
                  });
                  return { scale: vv ? vv.scale : null, sw: de.scrollWidth, cw: de.clientWidth, over: over.slice(0, 5) };
                }""")
                check(m["sw"] <= m["cw"] + 1, f"{w}px: 가로 넘침 0", m)
                check(m["scale"] == 1, f"{w}px: visualViewport.scale = 1", m)
                check(not m["over"], f"{w}px: 폭을 넘는 요소 0", m["over"])
                check(not errs2, f"{w}px: 스크립트 예외 0", errs2[:2])
                ctx2.close()

            check(not errs, "예외 0", errs[:2])
            browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

    print("\n" + ("ALL PASS — %d checks" % len(oks) if not fails else "FAILED %d: %s" % (len(fails), ", ".join(fails[:6]))))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
