#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🏁 『하버 나이트』 완결 탭 정식 아카이브 등록 검증 — 2026-12-14

  python3 tools/verify_harbor_night_20261214.py

검사 항목 (하나라도 실패하면 exit 1)
  1  완결 탭 작품 카드 5장 — 기존 4편 + 『하버 나이트』
  2  『하버 나이트』 카드 — 요일 카드 그림 cards/tue-a-harbor-night.jpg, 🏁 완결 표시
  3  카드를 누르면 작품 홈(제목·화요일·장르·소개문) + 회차 목록(0화 1편)
  4  0화를 열면 11장(표지+10컷)이 실제로 그려지고 등장인물 카드 4명(사진 포함)
  5  화요일 탭 — 새 작품 『선배님, 방재실 문 잠겼어요』 카드 + 완결 안내줄에
     『비상사태』·『하버 나이트』 둘 다 (12-14 이전에는 한 편만 적혔다)
  6  『하버 나이트』 0화는 월~일·본편 전체 목록에 서지 않는다 (완결 탭 전용)
  7  검색 — "하버" 로 찾으면 🏁 완결 배지와 함께 나온다
  8  390·360px 폭에서 가로 넘침 0 · 스크립트 예외 0
  9  완결 폴더·그림 보존 — 2026-12-12-intro-tue-a 의 11장 + 대본·episode.json 그대로
 10  index.json — series tue-a-harbor-night · completed true · thumbs·cards 파일 존재
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]          # work/fire-quiz
PRIVATE = ROOT.parent / "fire-study-private"
PORT = 8821
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
EP_ID = "2026-12-12-intro-tue-a"
KEY = "tue-a-harbor-night"

_LIBDIR = "/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBDIR):
    os.environ["LD_LIBRARY_PATH"] = _LIBDIR + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

fails, oks = [], []
REQS = []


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


def serve():
    return subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
                            cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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


def goto(page, url, wait=2600):
    page.goto(url, wait_until="load", timeout=45000)
    page.wait_for_timeout(wait)


def base(q):
    return f"http://127.0.0.1:{PORT}/preview-private.html?{q}"


def cards(page):
    return page.eval_on_selector_all(
        "#pvListUl .wt-work-btn",
        "ns => ns.map(n => ({t: n.textContent.replace(/\\s+/g,' ').trim(),"
        " series: n.getAttribute('data-series'), day: n.getAttribute('data-day'),"
        " img: !!n.querySelector('.wt-work-thumb img')}))")


def list_ids(page):
    return page.eval_on_selector_all("#pvListUl [data-ep]", "ns => ns.map(n => n.getAttribute('data-ep'))")


def main():
    from playwright.sync_api import sync_playwright

    # ── 10) 파일·메타 (정적 확인) ─────────────────────────────────
    print("\n[10] index.json · 그림 파일")
    idx = json.loads((PRIVATE / "webtoons" / "index.json").read_text(encoding="utf-8"))
    ent = next((e for e in idx["episodes"] if e.get("id") == EP_ID), None)
    check(bool(ent), f"index.json 에 {EP_ID} 항목", None)
    if ent:
        check(ent.get("series") == KEY, f"series = {KEY}", ent.get("series"))
        check(ent.get("completed") is True, "completed: true", ent.get("completed"))
        check(ent.get("kind") == "intro" and ent.get("episode_no") == 0, "kind intro · episode_no 0",
              (ent.get("kind"), ent.get("episode_no")))
        check(ent.get("episode") == f"{EP_ID}/episode.json", "episode 경로", ent.get("episode"))
        check("하버 나이트" in str(ent.get("seriesTitle")) + str(ent.get("title")), "제목에 『하버 나이트』",
              ent.get("title"))
    thumb = PRIVATE / "webtoons" / "thumbs" / f"{KEY}.jpg"
    card = PRIVATE / "webtoons" / "cards" / f"{KEY}.jpg"
    check(thumb.is_file(), f"대표 표지 thumbs/{KEY}.jpg", thumb.exists())
    check(card.is_file(), f"요일 카드 cards/{KEY}.jpg", card.exists())
    files = sorted(p.name for p in (PRIVATE / "webtoons" / EP_ID).glob("*"))
    check(len([f for f in files if f.endswith(".jpg")]) == 11,
          f"0화 폴더 그림 11장 보존 ({EP_ID})", files)
    check("cast.md" in files and "episode.json" in files, "대본 cast.md · episode.json 보존", files)
    swver = (ROOT / "sw.js").read_text(encoding="utf-8").split("const VERSION =")[1].split(";")[0]
    check("2026-12-14" in swver and '"2026-12-14h"' not in swver, "sw.js VERSION 갱신(12-14h 이후)", swver.strip())

    srv = serve()
    time.sleep(1.0)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx, page, errs = new_page(browser)

            # ── 1·2) 완결 탭 카드 ────────────────────────────────
            print("\n[1] 완결 탭")
            REQS.clear()
            goto(page, base("list=1&day=done"))
            tabs = page.eval_on_selector_all("#pvTabs button", "ns => ns.map(n => n.textContent.trim())")
            check(tabs[-1] == "완결" and len(tabs) == 8, "완결 탭이 여덟 번째", tabs)
            dcards = cards(page)
            check(len(dcards) == 6, "완결 작품 카드 6장(기존 5 + 『하버 나이트』)", [c["t"][:20] for c in dcards])
            mine = next((c for c in dcards if c["series"] == KEY), None)
            check(bool(mine), f"『하버 나이트』 카드 (data-series={KEY})", [c["series"] for c in dcards])
            if mine:
                check("하버 나이트" in mine["t"], "카드 제목 『하버 나이트』", mine["t"])
                check("완결" in mine["t"], "카드에 🏁 완결 표시", mine["t"])
                check("0화" in mine["t"], "카드에 회차 정보(0화)", mine["t"])
                check(mine["img"], "카드 그림이 그려졌다", mine)
            for t in ["지하 3층 탈출기", "비상사태", "특수팀 대리님", "코드네임 제로"]:
                check(any(t in c["t"] for c in dcards), f"기존 완결 카드 유지: 『{t}』", None)
            asked = [u for u in REQS if f"webtoons/cards/{KEY}.jpg" in u]
            check(bool(asked), f"요일 카드 그림 요청 = webtoons/cards/{KEY}.jpg",
                  [u.split("/contents/")[-1][:60] for u in REQS if "api.github" in u][-4:])

            # ── 3) 작품 홈 + 회차 목록 ────────────────────────────
            print("\n[3] 작품 홈 · 회차 목록")
            page.click(f'#pvListUl [data-series="{KEY}"]')
            page.wait_for_timeout(1400)
            home = page.eval_on_selector("#pvSeriesHome", "n => n.textContent.replace(/\\s+/g,' ').trim()")
            check("하버 나이트" in home, "작품 홈 제목", home[:120])
            check("화요일" in home, "작품 홈 요일 '화요일'", home[:160])
            check("해상 위험물 재난" in home, "작품 홈 장르", home[:200])
            check("위험물 부두" in home, "작품 홈 소개문(SERIES_META desc)", home[:260])
            check("완결" in home, "작품 홈 머리에 완결 표시", home[:220])
            rows = list_ids(page)
            check(rows == [EP_ID], "회차 목록 = 0화 1편", rows)
            head = page.eval_on_selector("#pvListHead", "n => n.textContent")
            check("완결" in head, "회차 목록 머리 '🏁 완결 회차'", head)
            sub = page.eval_on_selector("#pvListSub", "n => n.textContent")
            check("0화 소개" in sub or "완결" in sub, "회차 목록 부제", sub)

            # ── 4) 0화 본문 ──────────────────────────────────────
            print("\n[4] 0화 본문")
            goto(page, base(f"ep={EP_ID}"), wait=3200)
            pages_n = page.eval_on_selector_all("#pvStory .wt-cut", "ns => ns.length")
            check(pages_n == 11, "0화 11장(표지+10컷)이 그려진다", pages_n)
            # 그림은 lazy(보이는 근처만 로드·멀어지면 해제) — 모든 컷이 자기 차례에 로드되는지 본다
            seen = page.evaluate("""async () => {
              const im = [...document.querySelectorAll('#pvStory .wt-cut img')];
              const step = window.innerHeight * 0.7;
              const seen = new Set();
              function mark() { im.forEach((n, i) => { if (n.getAttribute('src')) seen.add(i); }); }
              for (let y = 0; y <= document.body.scrollHeight; y += step) {
                window.scrollTo(0, y);
                await new Promise(r => setTimeout(r, 420));
                mark();
              }
              window.scrollTo(0, document.body.scrollHeight);
              await new Promise(r => setTimeout(r, 900));
              mark();
              return {n: im.length, seen: seen.size,
                      failed: im.filter(n => n.classList.contains('pv-imgfail')).length};
            }""")
            check(seen["n"] == 11 and seen["seen"] == 11, "11장 그림이 모두 자기 차례에 로드된다", seen)
            check(seen["failed"] == 0, "깨진 그림 0장", seen)
            cast = page.eval_on_selector_all(".wt-cast-card", "ns => ns.map(n => n.textContent.replace(/\\s+/g,' ').trim())")
            check(len(cast) == 4, "등장인물 카드 4명", cast)
            for nm in ["강해린", "서유진", "송하람", "한도윤"]:
                check(any(nm in c for c in cast), f"등장인물 카드: {nm}", cast)
            cast_img = page.eval_on_selector_all(".wt-cast-photo.has-img", "ns => ns.length")
            check(cast_img == 4, "등장인물 카드에 0화 컷 사진", cast_img)

            # ── 5) 화요일 탭 ─────────────────────────────────────
            print("\n[5] 화요일 탭")
            goto(page, base("list=1&day=tue"))
            tcards = cards(page)
            check(any(c["series"] == "tue-a" and "선배님" in c["t"] for c in tcards),
                  "화 A 새 작품 『선배님, 방재실 문 잠겼어요』 카드 유지", [c["t"][:24] for c in tcards])
            check(not any(c["series"] == KEY for c in tcards), "『하버 나이트』는 화요일 칸에 서지 않는다", None)
            sep = page.eval_on_selector_all("#pvListUl .wt-list-sep", "ns => ns.map(n => n.textContent)")
            # 2026-12-14 윤인수 님 지시 — 요일 탭 작품 카드 아래 완결 안내줄은 없앴다
            check(not any("완결 탭에서" in s for s in sep), "요일 탭 아래 완결 안내줄 없음(12-14 지시)", sep)

            # ── 6) 월~일·본편 전체 누출 없음 ──────────────────────
            print("\n[6] 월~일·본편 전체")
            for day in ["mon", "tue", "wed", "thu", "fri", "sat", "sun", "all"]:
                goto(page, base(f"list=1&day={day}"), wait=1800)
                leaked = EP_ID in set(list_ids(page))
                check(not leaked, f"{day} 탭: 『하버 나이트』 0화 0건", None)

            # ── 7) 검색 ──────────────────────────────────────────
            print("\n[7] 검색")
            goto(page, base("list=1&day=done"))
            page.fill("#pvListQ", "하버")
            page.wait_for_timeout(900)
            srows = list_ids(page)
            badges = page.eval_on_selector_all("#pvListUl .wt-li-badge.done", "ns => ns.length")
            check(srows == [EP_ID], "검색 '하버' → 0화 1건", srows)
            check(badges >= 1, "검색 결과에 🏁 완결 배지", badges)

            # ── 8) 폭·예외 ───────────────────────────────────────
            print("\n[8] 모바일 폭")
            for w in (390, 360):
                ctx2, page2, errs2 = new_page(browser, width=w)
                goto(page2, base("list=1&day=done"), wait=2000)
                m = page2.evaluate("""() => {
                  const de = document.documentElement, vv = window.visualViewport;
                  const over = [];
                  document.querySelectorAll('*').forEach(n => {
                    if (n.closest('.pagenav, .fx-navbar')) return;
                    const r = n.getBoundingClientRect();
                    if (r.width > 0 && (r.right > de.clientWidth + 1.5 || r.left < -1.5)) over.push(n.tagName + '.' + n.className);
                  });
                  return {scale: vv ? vv.scale : null, sw: de.scrollWidth, cw: de.clientWidth, over: over.slice(0, 5)};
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
        try:
            srv.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass

    print("\n" + ("ALL PASS — %d checks" % len(oks) if not fails else "FAILED %d: %s" % (len(fails), ", ".join(fails[:6]))))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
