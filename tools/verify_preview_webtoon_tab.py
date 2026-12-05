#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""예습 웹툰 탭 검증 — 들어오면 기존 회차(11-29~12-05)가 먼저 보이고,
새 연재(12-06~)는 「🎬 새 연재」 전환 단추로만 열리며, 주소가 저절로
새 회차로 옮겨가지 않는지 실제 DOM 으로 확인한다.

GitHub API 응답은 비공개 저장소 파일로 갈아 끼우고, 페이지는 로컬
http.server 로 띄운다. (그림·대사는 공개 저장소에 없다.)

    python3 tools/verify_preview_webtoon_tab.py
"""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]          # work/fire-quiz
PRIVATE = ROOT.parent / "fire-study-private"
PORT = 8793

JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0a"
    "HBwcJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPDs0NDP/wAALCAABAAEBAREA/8QAFAABAAAAAAAA"
    "AAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AVN//2Q=="
)


def serve():
    return subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
        cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def route_api(page):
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
    return page.eval_on_selector(sel, "n => !(n.hidden || getComputedStyle(n).display === 'none')")


def texts(page, sel):
    return page.eval_on_selector(sel, "n => Array.from(n.children).map(c => c.textContent.trim())")


def main():
    from playwright.sync_api import sync_playwright

    srv = serve()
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
            ctx.add_init_script(
                "localStorage.setItem('fx_private_gh_token','github_pat_test');"
                "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,"
                "h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',"
                "exp:Date.now()+86400000}));"
            )
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            route_api(page)

            # ── 1) 웹툰탭 진입
            page.goto(f"http://127.0.0.1:{PORT}/preview.html", wait_until="load")
            page.wait_for_timeout(2500)
            check("진입: 기존 연재(제5화) 본문이 먼저 보임", vis(page, "#pvSerialStatic"))
            check("진입: 새 연재 화면으로 저절로 가지 않음", not vis(page, "#pvSerialLive"))
            check("진입: 주소에 ep= 가 붙지 않음", "ep=" not in page.url, page.url)
            chips = texts(page, "#pvSerialStatic .arch-row")
            print("   발행호 칩:", chips)
            check("발행호 칩 11-29~12-05 그대로", all(x in chips for x in ["11-29", "12-01", "12-02", "12-03", "12-04 ①", "12-04 ②"]) and any(c.startswith("12-05") for c in chips))
            check("기존↔새 전환 단추 있음", vis(page, "#pvSerialSwitch"))
            check("전환 단추: 기존 연재에 켜짐", page.eval_on_selector("#pvSwStatic", "n => n.classList.contains('on')"))

            # ── 2) 「🎬 새 연재」 누르면 새 연재가 열린다
            page.click("#pvSwLive")
            page.wait_for_timeout(2500)
            check("새 연재: 열림", vis(page, "#pvSerialLive"))
            check("새 연재: 기존 본문은 숨김", not vis(page, "#pvSerialStatic"))
            check("새 연재: 주소에 선택 회차", "ep=" in page.url, page.url)
            ncuts = page.eval_on_selector("#pvSerialStory", "n => n.querySelectorAll('section.wt-page').length")
            print("   새 연재 컷 수:", ncuts)
            check("새 연재: 컷 렌더", ncuts > 10)

            # ── 3) 「📚 기존 연재」로 복귀
            page.click("#pvSwStatic")
            page.wait_for_timeout(800)
            check("복귀: 기존 본문 다시 보임", vis(page, "#pvSerialStatic"))
            check("복귀: 새 연재 숨김", not vis(page, "#pvSerialLive"))
            check("복귀: 주소에 ep= 없음", "ep=" not in page.url, page.url)

            # ── 4) ?ep= 직접 링크는 그 회차를 연다
            page.goto(f"http://127.0.0.1:{PORT}/preview.html?ep=2026-12-06-serial-b", wait_until="load")
            page.wait_for_timeout(2200)
            check("직접 링크: 고른 회차 열림", "ep=2026-12-06-serial-b" in page.url and vis(page, "#pvSerialLive"), page.url)

            # ── 5) 고정 주소 페이지(preview-1205.html)도 자동 이동 없음
            page.goto(f"http://127.0.0.1:{PORT}/preview-1205.html", wait_until="load")
            page.wait_for_timeout(2500)
            check("1205 고정주소: 기존 본문 보임", vis(page, "#pvSerialStatic"))
            check("1205 고정주소: 주소에 ep= 없음", "ep=" not in page.url, page.url)
            check("1205 고정주소: 전환 단추 주입", vis(page, "#pvSerialSwitch"))

            check("연재 탭 스크립트 예외 없음", not errs, "; ".join(errs[:2]))

            # ── 5-1) 시안 하부탭도 묶음으로 열리고, 돌아오면 기존 연재 그대로
            page.goto(f"http://127.0.0.1:{PORT}/preview.html", wait_until="load")
            page.wait_for_timeout(2200)
            page.click('[data-wt-tab="pilot"]')
            page.wait_for_timeout(2500)
            gchips = texts(page, "#pvPilotChips")
            print("   시안 묶음 칩:", gchips)
            gcuts = page.eval_on_selector("#pvPilotStory", "n => n.querySelectorAll('section.wt-page').length")
            check("시안 탭: 묶음 칩 표시", len(gchips) >= 2, gchips)
            check("시안 탭: 묶음 컷 렌더", gcuts > 0, gcuts)
            page.click('[data-wt-tab="serial"]')
            page.wait_for_timeout(1000)
            check("시안→연재 복귀: 기존 본문 보임", vis(page, "#pvSerialStatic"))
            check("시안→연재 복귀: 주소에 ep= 없음", "ep=" not in page.url, page.url)

            # ── 6) preview-private.html 시안 탭 — 통합본 index.json
            page2 = ctx.new_page()
            errs2 = []
            page2.on("pageerror", lambda e: errs2.append(str(e)))
            route_api(page2)
            page2.goto(f"http://127.0.0.1:{PORT}/preview-private.html", wait_until="load")
            page2.wait_for_timeout(3000)
            pchips = texts(page2, "#pvArchRow") if page2.query_selector("#pvArchRow") else []
            print("   시안 칩:", pchips)
            ncuts2 = page2.eval_on_selector("#pvStory", "n => n.querySelectorAll('section.wt-page').length")
            check("시안 탭: 연결 카드 아님(열림)", page2.eval_on_selector("#pvConnect", "n => n.hidden"))
            check("시안 탭: 통합 칩 표시", any("참고용 A" in c for c in pchips) and any("참고용 B" in c for c in pchips))
            check("시안 탭: 컷 렌더", ncuts2 > 0, ncuts2)
            page2.click("#pvArchRow >> text=참고용 B")
            page2.wait_for_timeout(2500)
            ncuts_b = page2.eval_on_selector("#pvStory", "n => n.querySelectorAll('section.wt-page').length")
            bad = page2.eval_on_selector(
                "#pvStory",
                'n => n.querySelectorAll(\'.pv-imgfail, img[alt="그림을 불러오지 못했습니다"]\').length')
            print("   참고용 B 컷:", ncuts_b, "그림 실패:", bad)
            check("시안 탭: 참고용 B 열림(다른 폴더 그림 포함)", ncuts_b > 0)
            check("시안 탭: 그림 경로 실패 0", bad == 0)
            check("시안 탭: 스크립트 예외 없음", not errs2, "; ".join(errs2[:2]))

            browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

    print("\n" + ("ALL PASS" if not fails else "FAILED: " + ", ".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
