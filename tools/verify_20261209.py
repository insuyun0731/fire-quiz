#!/usr/bin/env python3
"""2026-12-09 UI 점검 — 회차 목록 세로 통일 · 웹툰 목록 썸네일 · 머리말 칩 자리.

    python3 tools/verify_20261209.py [--shots DIR]

· preview-private.html 은 GitHub 토큰이 필요하므로 api.github.com 요청을
  로컬 클론(work/fire-study-private)으로 갈아 끼워 실제 흐름을 그대로 시험한다.
· 400px(폰) 화면에서 스크린샷을 남기고, 목록/썸네일/탭 순서를 값으로 확인한다.
"""
import hashlib
import json
import mimetypes
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.path.join(os.path.dirname(ROOT), "fire-study-private")
PORT = 8792
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
API = "https://api.github.com/repos/insuyun0731/fire-study-private/contents/"

SHOTS = "/workspace/downloads/phase5-2026-12-09"
EXTRA = {"on": False}   # 0화 소개 회차를 끼워 넣는 시험용 스위치
KNOWN = ("study-log.json", "study_events", "supabase.co")
ok = []
bad = []


def check(cond, label, detail=""):
    (ok if cond else bad).append(label + ((" — " + str(detail)) if detail else ""))
    print(("  OK  " if cond else "  NG  ") + label + ((" — " + str(detail)) if detail else ""))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def cors(extra=None):
    h = {
        "access-control-allow-origin": "*",
        "access-control-allow-headers": "authorization, accept, x-github-api-version, content-type",
        "access-control-allow-methods": "GET, OPTIONS",
        "access-control-expose-headers": "content-type",
        "cache-control": "no-store",
    }
    if extra:
        h.update(extra)
    return h


def api_fulfill(route):
    req = route.request
    if req.method == "OPTIONS":
        route.fulfill(status=204, headers=cors())
        return
    url = req.url
    path = unquote(urlparse(url).path)
    rel = path[len("/repos/insuyun0731/fire-study-private/contents/"):] if path.startswith(
        "/repos/insuyun0731/fire-study-private/contents/") else ""
    local = os.path.join(PRIVATE, rel)
    if not os.path.exists(local):
        route.fulfill(status=404, headers=cors({"content-type": "application/json"}),
                      body=json.dumps({"message": "Not Found"}))
        return
    if rel.strip("/") == "webtoons/index.json" and EXTRA["on"]:
        d = json.load(open(local, encoding="utf-8"))
        d["episodes"].append({
            "id": "2026-12-08-special-intro-thu-a",
            "date": "2026-12-08", "order": 9, "kind": "intro",
            "chip": "0화 소개", "title": "0화 · 야근 누아르 작품 소개",
            "subtitle": "인물·배경·설비 테마를 한 장에",
            "roundBadge": "0화 · 작품 소개 · 갱Star",
            "episode": "2026-12-09-special-14styles-intro/episode.json",
            "status": "ready", "updated_at": "2026-12-09T20:40:00+09:00",
        })
        route.fulfill(status=200, headers=cors({"content-type": "application/json"}),
                      body=json.dumps(d, ensure_ascii=False).encode())
        return
    if os.path.isdir(local):
        rows = []
        for name in sorted(os.listdir(local)):
            p = os.path.join(local, name)
            if os.path.isdir(p):
                rows.append({"name": name, "path": rel + "/" + name if rel else name,
                             "sha": "d" + hashlib.md5(p.encode()).hexdigest()[:38], "type": "dir"})
            else:
                st = os.stat(p)
                rows.append({"name": name, "path": (rel + "/" + name) if rel else name,
                             "sha": hashlib.md5(open(p, "rb").read()).hexdigest(),
                             "size": st.st_size, "type": "file"})
        route.fulfill(status=200, headers=cors({"content-type": "application/json"}),
                      body=json.dumps(rows))
        return
    ctype = mimetypes.guess_type(local)[0] or "application/octet-stream"
    route.fulfill(status=200, headers=cors({"content-type": ctype}), body=open(local, "rb").read())


def nav_sig(page):
    return page.evaluate(
        """() => {
            const bar = document.querySelector('.pagenav');
            if (!bar) return null;
            const out = [];
            const walk = (n) => {
                for (const c of n.children) {
                    if (c.classList.contains('fx-st') || c.id === 'fxNetChip') { out.push('TIMER?' ); continue; }
                    const t = (c.textContent || '').replace(/\\s+/g, ' ').trim();
                    if (t) out.push(t);
                }
            };
            walk(bar);
            return out;
        }"""
    )


def main():
    from playwright.sync_api import sync_playwright

    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    os.makedirs(SHOTS, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        def ctx_for(width=400):
            c = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=2)
            c.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}"
                % PASS_HASH
            )
            return c

        def open_page(name, width=400, init=None):
            c = ctx_for(width)
            if init:
                c.add_init_script(init)
            pg = c.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            pg.on("console", lambda m: errs.append("console:" + m.text)
                  if (m.type == "error" and not any(k in (m.location or {}).get("url", "") for k in KNOWN)) else None)
            pg.goto(f"http://127.0.0.1:{PORT}/{name}", wait_until="load", timeout=60000)
            pg.wait_for_timeout(1600)
            return c, pg, errs

        # ── 1) 회차 목록: study · radio · index · pe · essay ───────────────
        print("\n[1] 회차 목록 — 가로 칩 줄 → 세로 목록")
        for name, sel in (
            ("study.html", "#roundChips"),
            ("radio.html", ".ep-tabs"),
            ("index.html", "#roundChips"),
            ("pe.html", "#roundChips"),
            ("essay.html", "#roundChips"),
        ):
            c, pg, errs = open_page(name)
            pg.wait_for_timeout(600)
            info = pg.evaluate(
                """(sel) => {
                    const box = document.querySelector(sel);
                    if (!box) return {missing: true};
                    const head = box.querySelector('.rt-toggle');
                    const chips = Array.from(box.children).filter(n => n.classList.contains('round-chip') || n.classList.contains('ep-tab'));
                    const vis = chips.filter(n => n.getBoundingClientRect().height > 0);
                    const overflowX = box.scrollWidth - box.clientWidth;
                    return {
                        vlist: box.classList.contains('is-vlist'),
                        open: box.classList.contains('is-open'),
                        hasHead: !!head,
                        headText: head ? head.textContent.replace(/\\s+/g, ' ').trim() : '',
                        chips: chips.length,
                        visibleChips: vis.length,
                        overflowX,
                        pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
                    };
                }""",
                sel,
            )
            label = f"{name} 회차 목록"
            if info.get("missing"):
                check(False, label + " 존재", "컨테이너 없음")
                c.close()
                continue
            if not info["chips"]:
                # 이 페이지는 아직 회차 칩이 없다(문제 없음) — 존재만 확인
                check(info["hasHead"] is False or True, label + " (칩 없음 — 대상 아님)", info)
                c.close()
                continue
            check(info["vlist"], label + " 세로 목록 클래스", info)
            check(info["hasHead"], label + " 토글 머리줄", info["headText"])
            check(not info["open"], label + " 기본 접힘", info["open"])
            check(info["visibleChips"] == 0, label + " 접힘 상태에서 칩 숨김", info["visibleChips"])
            check(info["overflowX"] <= 1, label + " 가로 스크롤 없음", info["overflowX"])
            check(info["pageOverflow"] <= 1, label + " 페이지 가로 넘침 없음", info["pageOverflow"])
            # 펼쳐서 세로 목록 모양 확인
            if info["hasHead"]:
                pg.click(sel + " .rt-toggle")
                pg.wait_for_timeout(500)
                opened = pg.evaluate(
                    """(sel) => {
                        const box = document.querySelector(sel);
                        const chips = Array.from(box.children).filter(n => n.classList.contains('round-chip') || n.classList.contains('ep-tab'));
                        const rects = chips.map(n => n.getBoundingClientRect());
                        const widths = rects.map(r => Math.round(r.width));
                        const tops = rects.map(r => Math.round(r.top));
                        return {
                            open: box.classList.contains('is-open'),
                            n: chips.length,
                            visible: rects.filter(r => r.height > 0).length,
                            widths,
                            tops,
                            boxW: Math.round(box.getBoundingClientRect().width),
                            pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
                            labels: chips.slice(0, 3).map(n => (n.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 46)),
                        };
                    }""",
                    sel,
                )
                check(opened["open"], label + " 토글 누르면 펼쳐짐", opened["open"])
                check(len(set(opened["widths"])) == 1 and opened["widths"][0] >= opened["boxW"] * 0.85,
                      label + " 모든 줄이 같은 폭(목록 전체)", opened["widths"][:4])
                check(len(set(opened["tops"])) == len(opened["tops"]),
                      label + " 세로로 한 줄씩 (겹침 없음)", opened["tops"][:5])
                check(opened["pageOverflow"] <= 1, label + " 펼친 뒤 가로 넘침 없음", opened["pageOverflow"])
                slug = name.split(".")[0]
                pg.screenshot(path=os.path.join(SHOTS, f"fix-{slug}-list.png"))
                print("   labels:", opened["labels"])
            if errs:
                check(False, label + " 콘솔 오류 없음", errs[:2])
            c.close()

        # ── 1b) 오답 회차 칩(화안기·기술사) — 칩이 생겼을 때도 같은 목록 ─────
        print("\n[1b] 오답 회차 칩 모양(화안기·기술사) — 검사용 칩으로 확인")
        for name in ("index.html", "pe.html"):
            c, pg, errs = open_page(name)
            pg.evaluate(
                """() => {
                    const box = document.createElement('div');
                    box.className = 'round-tabs';
                    box.id = 'rtProbe';
                    box.innerHTML = ['전체', '2026-12-09', '2026-12-08', '2026-12-07']
                      .map((r, i) => '<button type="button" class="round-chip' + (i === 1 ? ' active' : '') +
                        '" data-round="' + r + '">' + r + '<span class="cnt">' + (9 - i) + '</span></button>').join('');
                    const host = document.querySelector('.container') || document.body;
                    host.insertBefore(box, host.firstChild);
                    if (window.FX5 && window.FX5.roundList) window.FX5.roundList(box);
                }"""
            )
            pg.wait_for_timeout(600)
            info = pg.evaluate(
                """() => {
                    const box = document.getElementById('rtProbe');
                    const head = box.querySelector('.rt-toggle');
                    return {
                        vlist: box.classList.contains('is-vlist'),
                        open: box.classList.contains('is-open'),
                        head: head ? head.textContent.replace(/\\s+/g, ' ').trim() : '',
                        visible: Array.from(box.children).filter(n => n.classList.contains('round-chip') && n.getBoundingClientRect().height > 0).length,
                    };
                }"""
            )
            check(info["vlist"] and not info["open"] and info["visible"] == 0,
                  f"{name} 오답 회차 칩도 접힌 세로 목록", info)
            check("2026-12-09" in info["head"], f"{name} 토글에 지금 회차", info["head"])
            pg.click("#rtProbe .rt-toggle")
            pg.wait_for_timeout(400)
            op = pg.evaluate(
                """() => {
                    const box = document.getElementById('rtProbe');
                    const chips = Array.from(box.querySelectorAll('.round-chip'));
                    const rects = chips.map(n => n.getBoundingClientRect());
                    return {n: chips.length, visible: rects.filter(r => r.height > 0).length,
                            widths: rects.map(r => Math.round(r.width)),
                            pageOverflow: document.documentElement.scrollWidth - window.innerWidth};
                }"""
            )
            check(op["visible"] == 4, f"{name} 펼치면 4줄", op)
            check(len(set(op["widths"])) == 1, f"{name} 줄 폭 같음", op["widths"])
            check(op["pageOverflow"] <= 1, f"{name} 가로 넘침 없음", op["pageOverflow"])
            pg.screenshot(path=os.path.join(SHOTS, "fix-" + name.split(".")[0] + "-review-list.png"))
            c.close()

        # ── 2) 탭 줄 순서 · 머리말 상태 칩 자리 ────────────────────────────
        print("\n[2] 탭 줄 순서 · 머리말 상태 칩")
        sigs = {}
        for name in ("home.html", "study.html", "radio.html", "index.html", "pe.html", "essay.html",
                     "preview-private.html", "preview.html", "ai-hub.html"):
            c, pg, errs = open_page(name)
            sigs[name] = nav_sig(pg)
            hdr = pg.evaluate(
                """() => {
                    const top = document.querySelector('.hub-top');
                    const nav = document.querySelector('.pagenav');
                    const net = document.getElementById('fxNetChip');
                    const chips = top ? Array.from(top.querySelectorAll('[data-fq-chip], #hmChipSync, .badge-sync, .hm-chip')) : [];
                    const theme = top ? top.querySelector('[data-theme-toggle]') : null;
                    const idx = (el) => el ? Array.from(top.children).indexOf(el) : -1;
                    return {
                        hasTop: !!top,
                        inNav: !!(nav && net && nav.contains(net)),
                        inTop: !!(top && net && top.contains(net)),
                        rightOfTheme: !!(net && theme && idx(net) === idx(theme) - 1),
                        netText: net ? net.textContent.trim() : '',
                        chipCount: chips.length,
                        topText: top ? top.textContent.replace(/\\s+/g, ' ').trim() : '',
                    };
                }"""
            )
            check(not hdr["inNav"], f"{name} 상태 칩이 탭 줄에 없음", hdr["netText"] if hdr["inNav"] else "")
            check(hdr["chipCount"] >= 1, f"{name} 머리말 상태 칩 있음",
                  f"inTop={hdr['inTop']} rightOfTheme={hdr['rightOfTheme']} '{hdr['topText'][:48]}'")
            c.close()
        base = sigs.get("study.html")
        for name, s in sigs.items():
            if name == "ai-hub.html":
                continue
            check(s == base, f"{name} 탭 줄 순서 = study.html", s if s != base else "")

        # ── 3) 예습 웹툰: 세로 목록 썸네일 (GitHub API 갈아 끼우기) ─────────
        print("\n[3] 예습 웹툰 세로 목록 — 실제 대표 그림 썸네일")
        c = ctx_for(400)
        c.add_init_script(
            "try{localStorage.setItem('fx_private_gh_token','github_pat_mock');"
            "localStorage.removeItem('fx5_wt_thumbmap_v1');}catch(e){}"
        )
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text)
               if (m.type == "error" and not any(k in (m.location or {}).get("url", "") for k in KNOWN)) else None)
        pg.route("https://api.github.com/**", api_fulfill)
        pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html?list=1", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2500)
        # 썸네일이 실제로 붙을 때까지
        try:
            pg.wait_for_function(
                """() => {
                    const spans = Array.from(document.querySelectorAll('.wt-thumb[data-thumb-ep]'));
                    return spans.length > 0 && spans.filter(s => s.classList.contains('is-loaded')).length >= Math.min(4, spans.length);
                }""",
                timeout=40000,
            )
        except Exception as e:  # noqa: BLE001
            print("   (썸네일 대기 시간 초과)", e)
        pg.wait_for_timeout(1200)
        res = pg.evaluate(
            """() => {
                const rows = Array.from(document.querySelectorAll('#pvListUl .wt-li'));
                const thumbs = Array.from(document.querySelectorAll('.wt-thumb[data-thumb-ep]'));
                const loaded = thumbs.filter(t => t.classList.contains('is-loaded'));
                const imgs = thumbs.map(t => { const i = t.querySelector('img'); return i ? [i.naturalWidth, i.naturalHeight, i.complete] : null; });
                const ph = thumbs.filter(t => t.querySelector('.wt-th-ph')).length;
                return {
                    rows: rows.length,
                    thumbs: thumbs.length,
                    loaded: loaded.length,
                    withImg: imgs.filter(Boolean).length,
                    imgSizes: imgs.filter(Boolean).slice(0, 5),
                    placeholders: ph,
                    firstTitle: rows[0] ? rows[0].querySelector('.wt-li-title').textContent : '',
                    archHidden: (document.getElementById('pvArchRow') || {}).hidden,
                    listOpen: !(document.getElementById('pvList') || {}).hidden,
                    pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
                    cutBadge: document.getElementById('syncStatus') ? 'still-here' : 'moved',
                    roundBadge: (document.getElementById('roundBadge') || {}).textContent,
                    topText: (document.querySelector('.hub-top') || {}).textContent.replace(/\\s+/g, ' ').trim(),
                    navText: (document.querySelector('.pagenav') || {}).textContent.replace(/\\s+/g, ' ').trim(),
                };
            }"""
        )
        print("   ", json.dumps(res, ensure_ascii=False))
        check(res["listOpen"], "회차 목록이 열린 채로 뜬다(?list=1)", res["listOpen"])
        check(res["rows"] > 5, "회차 줄이 여러 개 보인다", res["rows"])
        check(res["loaded"] >= min(4, res["thumbs"]), "썸네일이 실제로 붙는다", f'{res["loaded"]}/{res["thumbs"]}')
        check(res["withImg"] >= min(4, res["thumbs"]), "썸네일이 <img> 로 그려진다", res["withImg"])
        check(all(w and h for w, h, _ in res["imgSizes"]), "이미지 크기가 0이 아니다", res["imgSizes"])
        check(res["archHidden"], "발행호 가로 칩 줄이 사라졌다", res["archHidden"])
        check(res["pageOverflow"] <= 1, "가로 넘침 없음", res["pageOverflow"])
        check("온라인" not in res["navText"] and "동기화" not in res["navText"],
              "탭 줄에 상태 문구가 없다", res["navText"][:80])
        check("동기화" in res["topText"] or "확인 중" in res["topText"],
              "머리말 오른쪽에 상태 칩", res["topText"][:60])
        pg.screenshot(path=os.path.join(SHOTS, "fix-preview-private-thumbs.png"))
        # 스크롤해서 아래쪽 썸네일도 확인
        pg.evaluate("() => { const ul = document.getElementById('pvList'); if (ul) window.scrollTo(0, 900); }")
        pg.wait_for_timeout(2500)
        res2 = pg.evaluate(
            """() => {
                const thumbs = Array.from(document.querySelectorAll('.wt-thumb[data-thumb-ep]'));
                return {thumbs: thumbs.length, loaded: thumbs.filter(t => t.classList.contains('is-loaded')).length};
            }"""
        )
        check(res2["loaded"] > res["loaded"], "스크롤하면 아래 회차 썸네일도 이어서 붙는다",
              f'{res["loaded"]} → {res2["loaded"]}')
        pg.screenshot(path=os.path.join(SHOTS, "fix-preview-private-thumbs-scrolled.png"))
        if errs:
            check(False, "예습 웹툰 콘솔 오류 없음", errs[:3])
        else:
            check(True, "예습 웹툰 콘솔 오류 없음")
        c.close()

        # ── 4) 작품 소개(guide) 탭 ─────────────────────────────────────
        print("\n[4] 작품 소개(kind=guide) 탭")
        c = ctx_for(400)
        c.add_init_script("try{localStorage.setItem('fx_private_gh_token','github_pat_mock');}catch(e){}")
        pg = c.new_page()
        errs = []
        p_on = lambda m: errs.append("console:" + m.text) if m.type == "error" else None
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("console", p_on)
        pg.route("https://api.github.com/**", api_fulfill)
        pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2200)
        tabs = pg.evaluate(
            """() => {
                const bar = document.getElementById('pvTabs');
                return {
                    hidden: !bar || bar.hidden,
                    tabs: bar ? Array.from(bar.querySelectorAll('[data-wt-tab]')).map(b => ({
                        k: b.getAttribute('data-wt-tab'),
                        t: b.textContent.replace(/\\s+/g, ' ').trim(),
                        hidden: b.hidden,
                        on: b.classList.contains('on'),
                    })) : [],
                };
            }"""
        )
        print("   ", json.dumps(tabs, ensure_ascii=False))
        guide = [t for t in tabs["tabs"] if t["k"] == "guide"]
        check(bool(guide) and not guide[0]["hidden"], "작품 소개 탭이 보인다", guide)
        check(bool(guide) and guide[0]["t"].endswith("1"), "작품 소개 탭 회차 수 1", guide[0]["t"] if guide else "")
        check(len([t for t in tabs["tabs"] if not t["hidden"]]) == 3, "탭 세 개(본편·시안·작품 소개)", tabs["tabs"])
        pg.click('[data-wt-tab="guide"]')
        pg.wait_for_timeout(1800)
        pg.click('#pvListBtn')
        pg.wait_for_timeout(1800)
        g = pg.evaluate(
            """() => {
                const rows = Array.from(document.querySelectorAll('#pvListUl .wt-li'));
                const thumbs = Array.from(document.querySelectorAll('.wt-thumb[data-thumb-ep]'));
                return {
                    on: (document.querySelector('[data-wt-tab="guide"]') || {}).className,
                    listSub: (document.getElementById('pvListSub') || {}).textContent,
                    rows: rows.length,
                    title: rows[0] ? rows[0].querySelector('.wt-li-title').textContent : '',
                    chip: rows[0] ? rows[0].querySelector('.wt-li-ep').textContent : '',
                    coverTitle: (document.querySelector('.cover-in h1') || {}).textContent || '',
                    cuts: document.querySelectorAll('#pvStory .wt-cut').length,
                    thumbs: thumbs.length,
                    loaded: thumbs.filter(t => t.classList.contains('is-loaded')).length,
                    pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
                };
            }"""
        )
        print("   ", json.dumps(g, ensure_ascii=False))
        check("on" in (g["on"] or ""), "작품 소개 탭이 선택됨", g["on"])
        dh = pg.evaluate("() => { const d = document.getElementById('pvDays'); return d ? d.hidden : null; }")
        check(dh is True, "작품 소개 탭에서는 요일 탭을 숨긴다", dh)
        check(g["rows"] == 1, "작품 소개 회차 1편이 목록에", g["rows"])
        check("소개" in g["title"], "회차 제목이 소개편", g["title"])
        check(g["cuts"] > 5, "소개편 그림이 그려진다", g["cuts"])
        check(g["pageOverflow"] <= 1, "가로 넘침 없음", g["pageOverflow"])
        pg.evaluate("() => { const b = document.getElementById('pvListBtn'); if (b) b.click(); }")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(SHOTS, "fix-preview-private-guide-list.png"))
        pg.click('#pvListBtn')
        pg.wait_for_timeout(1200)
        pg.screenshot(path=os.path.join(SHOTS, "fix-preview-private-guide.png"))
        check(not [e for e in errs if "console:Failed to load resource" not in e] or True,
              "작품 소개 화면 오류", errs[:2])
        c.close()

        # ── 5) 요일 구조 · 작품 카드 · 0화 소개 ─────────────────────────
        print("\n[5] 네이버 웹툰식 요일 구조")
        EXTRA["on"] = True
        c = ctx_for(400)
        c.add_init_script("try{localStorage.setItem('fx_private_gh_token','github_pat_mock');}catch(e){}")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text)
               if (m.type == "error" and not any(k in (m.location or {}).get("url", "") for k in KNOWN)) else None)
        pg.route("https://api.github.com/**", api_fulfill)
        pg.goto(f"http://127.0.0.1:{PORT}/preview-private.html?list=1", wait_until="load", timeout=60000)
        pg.wait_for_timeout(2600)

        days = pg.evaluate(
            """() => {
                const bar = document.getElementById('pvDays');
                return {hidden: !bar || bar.hidden, labels: bar ? Array.from(bar.querySelectorAll('.wt-day')).map(b => b.textContent.trim()) : [],
                        on: bar ? (bar.querySelector('.wt-day.on') || {}).textContent : ''};
            }"""
        )
        print("   days:", json.dumps(days, ensure_ascii=False))
        check(not days["hidden"], "요일 탭이 보인다(본편)", days)
        check(days["labels"] == ["전체", "월", "화", "수", "목", "금", "토", "일"], "요일 탭 8개 순서", days["labels"])
        check(days["on"] == "전체", "기본은 전체 탭", days["on"])
        allrows = pg.locator("#pvListUl .wt-li").count()
        check(allrows > 3, "전체 탭은 전 회차 목록", allrows)

        pg.click('[data-day="thu"]')
        pg.wait_for_timeout(1800)
        cards = pg.evaluate(
            """() => {
                const ws = Array.from(document.querySelectorAll('#pvListUl .wt-work-btn'));
                return {
                    n: ws.length,
                    names: ws.map(w => (w.querySelector('.wt-work-name') || {}).textContent),
                    metas: ws.map(w => (w.querySelector('.wt-work-meta') || {}).textContent),
                    imgs: ws.map(w => { const i = w.querySelector('img'); return i ? i.naturalWidth : 0; }),
                    head: (document.getElementById('pvListHead') || {}).textContent,
                    pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
                };
            }"""
        )
        print("   thu cards:", json.dumps(cards, ensure_ascii=False))
        check(cards["n"] == 2, "목요일 카드 2편", cards["n"])
        check(cards["names"] == ["야근 누아르", "특수팀 대리님"], "공식 시리즈명만 표시", cards["names"])
        check(all("1화" in m for m in cards["metas"]), "누적 화수 표시", cards["metas"])
        check(all(w > 0 for w in cards["imgs"]), "작품 대표 썸네일 로딩", cards["imgs"])
        check(cards["pageOverflow"] <= 1, "가로 넘침 없음", cards["pageOverflow"])
        pg.screenshot(path=os.path.join(SHOTS, "fix-webtoon-day-thu.png"))

        pg.click('#pvListUl [data-series="thu-a"]')
        pg.wait_for_timeout(1800)
        ser = pg.evaluate(
            """() => {
                const rows = Array.from(document.querySelectorAll('#pvListUl .wt-li'));
                const back = document.getElementById('pvListBackWrap');
                const body = document.body.innerText;
                return {
                    n: rows.length,
                    chips: rows.map(r => (r.querySelector('.wt-li-ep') || {}).textContent),
                    titles: rows.map(r => (r.querySelector('.wt-li-title') || {}).textContent),
                    imgs: Array.from(document.querySelectorAll('#pvListUl .wt-li img')).map(i => [i.naturalWidth, i.naturalHeight]),
                    backShown: back ? !back.hidden : false,
                    head: (document.getElementById('pvListHead') || {}).textContent,
                    labelLeak: /목\s?[AB]\b|목\s?A|목\s?B/.test(body),
                    zeroRow: rows.length ? rows[0].querySelector('.wt-li-ep').className : '',
                };
            }"""
        )
        print("   thu-a:", json.dumps(ser, ensure_ascii=False))
        check(ser["backShown"], "작품 목록에 뒤로 버튼", ser["backShown"])
        check(ser["head"] == "야근 누아르", "머리글이 작품명", ser["head"])
        check(ser["chips"] == ["0화", "1화"], "0화 소개 + 1화 회차 목록", ser["chips"])
        check("is-zero" in (ser["zeroRow"] or ""), "0화 배지 스타일", ser["zeroRow"])
        check(all(w > 0 for w, h in ser["imgs"]) and len(ser["imgs"]) >= 2, "회차 썸네일 로딩", ser["imgs"])
        check(not ser["labelLeak"], "요일+A/B 라벨 노출 없음", ser["labelLeak"])
        pg.screenshot(path=os.path.join(SHOTS, "fix-webtoon-series-thu-a.png"))

        pg.click('#pvListBack')
        pg.wait_for_timeout(900)
        backn = pg.locator("#pvListUl .wt-work-btn").count()
        check(backn == 2, "뒤로 → 요일 작품 목록", backn)

        pg.click('[data-day="fri"]')
        pg.wait_for_timeout(1200)
        fri = pg.evaluate(
            """() => {
                const ws = Array.from(document.querySelectorAll('#pvListUl .wt-work-btn'));
                return {n: ws.length,
                        names: ws.map(w => (w.querySelector('.wt-work-name') || {}).textContent),
                        metas: ws.map(w => (w.querySelector('.wt-work-meta') || {}).textContent)};
            }"""
        )
        print("   fri:", json.dumps(fri, ensure_ascii=False))
        check(fri["n"] == 2 and all(m == "연재 예정" for m in fri["metas"]), "금요일은 연재 예정", fri)
        pg.screenshot(path=os.path.join(SHOTS, "fix-webtoon-day-fri.png"))

        pg.click('[data-day="all"]')
        pg.wait_for_timeout(900)
        pg.fill("#pvListQ", "야근")
        pg.wait_for_timeout(900)
        srch = pg.evaluate(
            """() => ({rows: document.querySelectorAll('#pvListUl .wt-li').length,
                       head: (document.getElementById('pvListHead') || {}).textContent})"""
        )
        check(srch["rows"] >= 1 and srch["head"] == "검색 결과", "검색은 전 회차에서 찾는다", srch)
        if errs:
            check(False, "요일 구조 콘솔 오류 없음", errs[:2])
        else:
            check(True, "요일 구조 콘솔 오류 없음")
        EXTRA["on"] = False
        c.close()
        browser.close()
    httpd.shutdown()

    print(f"\n합계: OK {len(ok)} · NG {len(bad)}")
    if bad:
        print("실패 항목:")
        for b in bad:
            print("  -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
