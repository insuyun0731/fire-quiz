# -*- coding: utf-8 -*-
"""2026-12-14 아침 교안(제18장 NFTC 103B) 설치본 실렌더 검증 — 400·760·1120px, 라이트·다크.

    cd /workspace/work/tmp-nav1213 && LD_LIBRARY_PATH=/workspace/.local/chromeflat \
        python3 /workspace/work/fire-quiz/tools/check_1214_study.py
"""
import json
import pathlib
import sys

sys.path.insert(0, "/workspace/work/tmp-nav1213")
import common  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

DL = pathlib.Path("/workspace/downloads")
BASE = "http://127.0.0.1:8081/study.html"
WIDTHS = [400, 760, 1120]
fails = []


def check(cond, msg, extra=""):
    print(("  OK  " if cond else "  ✗   ") + msg + ((" — " + str(extra)) if extra != "" else ""))
    if not cond:
        fails.append(msg)


NAVJS = """() => {const de=document.documentElement;
 const nav=document.querySelector('.pagenav.fx-navbar');
 const k=nav?[...nav.children].filter(c=>getComputedStyle(c).display!=='none'&&c.getBoundingClientRect().width>4):[];
 const f=k[0]?k[0].getBoundingClientRect():null;
 const h=k[0]?Math.round(k[0].getBoundingClientRect().height):null;
 const tops=new Set(k.map(c=>Math.round(c.getBoundingClientRect().top)));
 return {theme:de.dataset.theme||'light', docW:de.scrollWidth, winW:innerWidth,
   navH:nav?Math.round(nav.getBoundingClientRect().height):0, itemH:h, n:k.length, rows:tops.size};}"""


def run(pg, tag):
    over = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    check(over <= 1, f"[{tag}] 가로 넘침 0", over)
    st = pg.evaluate(NAVJS)
    check(st["navH"] > 0 and st["navH"] < 64, f"[{tag}] 상단 메뉴바 1줄 유지", f"h={st['navH']} item={st['itemH']} rows={st['rows']}")
    badge = pg.inner_text("#roundBadge")
    check("2026-12-14" in badge, f"[{tag}] 배지가 이번 회차", badge)
    secs = pg.evaluate("() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) .ch-sec')).map(e=>e.id).filter(Boolean)")
    check(all(s in secs for s in ["s181", "s182", "s183", "s184", "s185", "s186"]), f"[{tag}] s181~s186 표시", secs[:8])
    # 표 가로 스크롤은 .tbl-scroll 안에서만 허용
    bad = pg.evaluate("""() => Array.from(document.querySelectorAll('.round-panel:not([hidden]) *')).filter(e=>{
      if(e.scrollWidth<=e.clientWidth+2) return false;
      if(e.closest('.tbl-scroll')) return false;
      if(['INPUT','SELECT','CANVAS','SVG'].includes(e.tagName)) return false;
      const cs=getComputedStyle(e);
      if(cs.textOverflow==='ellipsis' && cs.overflow!=='visible') return false; /* 한 줄 말줄임은 이전 회차부터의 설계 */
      return true;}).length""")
    check(bad == 0, f"[{tag}] 표 밖 가로 넘침 요소 0", bad)


def sims(pg, tag):
    v = pg.inner_text("#es1V")
    check(v.strip() == "385.533", f"[{tag}] 시뮬레이터 ① 기본 수원 385.533", v)
    q12 = pg.inner_text("#es1Q12")
    check(q12.strip() == "6,425.55", f"[{tag}] 12개 동시 방수량 6,425.55", q12)
    chip = pg.inner_text("#es1ChipC")
    check("385.533" in chip, f"[{tag}] 판정 칩 수원 385.533", chip)
    narr = pg.inner_text("#es1Narr")
    check("385.533" in narr, f"[{tag}] 낭독문 수원 385.533", narr[-40:])
    # 미달 프리셋
    pg.click("#es1Bad")
    pg.wait_for_timeout(250)
    check(pg.inner_text("#es1Min").strip() == "0.28", f"[{tag}] 미달 프리셋 후 표 최소 0.28", pg.inner_text("#es1Min"))
    check("미달" in pg.inner_text("#es1ChipA"), f"[{tag}] 미달 칩", pg.inner_text("#es1ChipA"))
    # 충족 프리셋
    pg.click("#es1Good")
    pg.wait_for_timeout(200)
    check("충족" in pg.inner_text("#es1ChipA"), f"[{tag}] 충족 칩", pg.inner_text("#es1ChipA"))
    # 재생 / 일시정지
    pg.click("#es1Play")
    pg.wait_for_timeout(500)
    check(pg.evaluate("() => document.getElementById('es1Play').getAttribute('aria-pressed')") == "true", f"[{tag}] 재생 눌림")
    pg.click("#es1Play")
    pg.wait_for_timeout(300)
    check(pg.evaluate("() => document.getElementById('es1Play').getAttribute('aria-pressed')") == "false", f"[{tag}] 일시정지 복귀")
    # 해설 듣기
    pg.click("#es1NarrBtn")
    pg.wait_for_timeout(400)
    on1 = pg.evaluate("() => document.getElementById('es1NarrBtn').getAttribute('aria-pressed')")
    txt1 = pg.inner_text("#es1NarrBtn")
    spoke = pg.evaluate("() => (window.__narrSpoke || [])")
    check(on1 == "true" and "멈춤" in txt1, f"[{tag}] 해설 듣기 켜짐", (on1, txt1))
    check(bool(spoke) and "385.533" in spoke[0], f"[{tag}] 낭독 문장이 현재 값(385.533)을 담음", (spoke[0][-30:] if spoke else "없음"))
    pg.click("#es1NarrBtn")
    pg.wait_for_timeout(250)
    check(pg.evaluate("() => document.getElementById('es1NarrBtn').getAttribute('aria-pressed')") == "false", f"[{tag}] 해설 멈춤 복귀")
    # 표에 값 없는 조합(9.1·7.6 + K 360)
    pg.evaluate("() => {document.querySelector('#es1Row .pw-mode[data-row=\"0\"]').click(); document.querySelector('#es1K .pw-mode[data-k=\"2\"]').click();}")
    pg.wait_for_timeout(300)
    check(pg.inner_text("#es1Min").strip() == "—", f"[{tag}] 값 없는 칸 표시 —", pg.inner_text("#es1Min"))
    check("임의 압력의 계산값" in pg.inner_text("#es1ChipB"), f"[{tag}] 임의 압력의 계산값 구분", pg.inner_text("#es1ChipB"))
    check("법정 최소수원 아님" in pg.inner_text("#es1ChipC"), f"[{tag}] 법정 최소수원 아님 표시", pg.inner_text("#es1ChipC"))
    check("임의 압력의 계산값" in pg.inner_text("#es1Narr"), f"[{tag}] 낭독문에 임의 계산값 안내", "ok")
    # 초기화
    pg.click("#es1Reset")
    pg.wait_for_timeout(400)
    check(pg.inner_text("#es1V").strip() == "385.533", f"[{tag}] 초기화 후 385.533 복귀", pg.inner_text("#es1V"))
    # 시뮬레이터 ②
    pg.click("#es2Play")
    pg.wait_for_timeout(400)
    check(pg.evaluate("() => document.getElementById('es2Play').getAttribute('aria-pressed')") == "true", f"[{tag}] ② 재생")
    pg.click("#es2Play")
    pg.wait_for_timeout(250)
    pg.click("#es2Reset")
    pg.wait_for_timeout(300)
    over2 = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    check(over2 <= 1, f"[{tag}] 조작 후 가로 넘침 0", over2)


def modal(pg, tag):
    pg.evaluate("() => {const m=document.querySelector('.round-panel:not([hidden]) [data-inspection-mount]'); const b=m&&m.querySelector('[data-inspection-btn]'); if(b) b.scrollIntoView({block:'center'});}")
    btn = pg.locator(".round-panel:not([hidden]) [data-inspection-mount] [data-inspection-btn]").first
    btn.click(timeout=8000)
    pg.wait_for_timeout(600)
    body = pg.inner_text("body")
    check("검수표" in body and "화재조기진압용" in body, f"[{tag}] 검수표 모달 열림", "ok")
    check("수원 숫자 표시" in body, f"[{tag}] 검수표에 수원 숫자 표시 항목", "ok")
    check("2026-12-14 06:50" in body, f"[{tag}] 검수표 갱신 시각", "ok")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)


with sync_playwright() as p:
    servers = common.start()
    b = p.chromium.launch()
    try:
        for theme in ("light", "dark"):
            for w in WIDTHS:
                ctx = b.new_context(viewport={"width": w, "height": 900}, device_scale_factor=1)
                common.prep(ctx, theme)
                pg = ctx.new_page()
                pg.add_init_script("try{if(window.speechSynthesis){window.__narrSpoke=[];window.speechSynthesis.speak=function(u){window.__narrSpoke.push((u&&u.text)||'');};}}catch(e){}")
                errs, console_errs, resp_errs = [], [], []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: console_errs.append(m.text) if (m.type == "error" and "Failed to load resource" not in m.text) else None)
                pg.on("response", lambda r: resp_errs.append((r.status, r.url)) if r.status >= 400 else None)
                pg.goto(BASE, wait_until="domcontentloaded", timeout=45000)
                pg.wait_for_timeout(2200)
                tag = f"{w}-{theme}"
                run(pg, tag)
                sims(pg, tag)
                modal(pg, tag)
                unexpected = [x for x in resp_errs if "study_events" not in x[1]]
                check(not unexpected, f"[{tag}] 예상 밖 HTTP 오류 0", unexpected[:3])
                check(not console_errs and not errs, f"[{tag}] 콘솔·페이지 오류 0", (console_errs[:2], errs[:2]))
                ctx.close()
        # 대표 캡처 2장 (400px 다크)
        ctx = b.new_context(viewport={"width": 400, "height": 900}, device_scale_factor=2)
        common.prep(ctx, "dark")
        pg = ctx.new_page()
        pg.goto(BASE, wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_timeout(2500)
        pg.evaluate("() => {const b=document.getElementById('fxUpdBanner'); if(b) b.remove(); const t=document.querySelector('.round-panel:not([hidden]) .tbl-cap'); if(t) t.scrollIntoView({block:'start'});}")
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(DL / "study-1214-400-dark.png"))
        print("  ·  캡처:", DL / "study-1214-400-dark.png")
        pg.evaluate("() => {const b=document.getElementById('fxUpdBanner'); if(b) b.remove(); const s=document.getElementById('esfr1'); s.scrollIntoView({block:'start'});}")
        pg.wait_for_timeout(1200)
        pg.locator("#esfr1").screenshot(path=str(DL / "study-1214-sim-400-dark.png"))
        print("  ·  캡처:", DL / "study-1214-sim-400-dark.png")
        v = pg.inner_text("#es1V")
        print("  ·  캡처 시점 #es1V =", v)
        ctx.close()
    finally:
        b.close()
        for s in servers:
            s.shutdown()

print("\n결과:", "PASS" if not fails else f"FAIL {len(fails)}건")
for f in fails:
    print("  -", f)
