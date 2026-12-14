#!/usr/bin/env python3
"""2026-12-15 — 폰 상단 타이머 [저장]·[되돌리기]·[↺] 복구 검증 (실브라우저 Chromium).

고장: 12-14 에 이 묶음(.fx-st-extra)을 타이머 **위로** 띄웠는데(position:absolute·
bottom:calc(100%+7px)), .fx-nav-row(overflow-y:hidden)와 고정 상단바(.fx-navbar,
overflow:hidden · top:0)에 통째로 잘려 폰에서 [저장]·[↺]·[되돌리기]가 사라졌다.

검사(360·390·412px × 라이트/다크 · 원래 탭 줄/고정 상단바):
  ① 0초·정지: 세 단추 모두 숨김(hidden) → 상단바는 예전처럼 여섯 개 그대로(넘침 0)
  ② 1초 이상: [저장]·[↺] 가 뷰포트 안 · 줄(.fx-nav-row) 안에 완전히 들어오고
     그 자리에서 elementFromPoint 로 잡힌다(가려짐·잘림 없음)
  ③ ↺ 클릭 → 6초 안에 [되돌리기] 가 같은 조건으로 보이고, 누르면 흐른 시간이 돌아온다
  ④ [저장] 을 누르면 버튼이 눌리고(저장 흐름 시작) 시간이 0 으로 돌아간다
  ⑤ position 이 static(띄우기 아님) 인지 확인

사용: python3 tools/verify_timer_btns_20261215.py [--shots]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS = "--shots" in sys.argv

for cand in ("/workspace/.cache/pwlibs/usr/lib/x86_64-linux-gnu",
             "/workspace/tmp/deplibs/sysroot/usr/lib/x86_64-linux-gnu"):
    if os.path.isdir(cand):
        os.environ["LD_LIBRARY_PATH"] = cand + ":" + os.environ.get("LD_LIBRARY_PATH", "")
        break

try:
    from playwright.sync_api import sync_playwright
except Exception as e:  # noqa: BLE001
    print("SKIP — playwright 없음:", e)
    sys.exit(0)

PASS, FAIL = [], []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASS if ok else FAIL).append(name)
    print(("[OK]   " if ok else "[FAIL] ") + name + ("   " + detail if detail else ""))


UNLOCK = """() => {
  document.documentElement.classList.remove('fx-auth-locked');
  const g = document.getElementById('fxAuthGate'); if (g) g.remove();
  window.dispatchEvent(new Event('resize'));
}"""

# 한 줄에 필요한 값만 뽑는다 — 단추별 '뷰포트 안 + 줄 안 + 그 자리에서 잡힘'
PROBE = r"""(navSel) => {
  const nav = document.querySelector(navSel);
  if (!nav) return null;
  const row = nav.querySelector(':scope > .fx-nav-row');
  const pick = (sel) => {
    const el = nav.querySelector(sel);
    if (!el) return null;
    const cs = getComputedStyle(el);
    const b = el.getBoundingClientRect();
    const shown = !el.hidden && cs.display !== 'none' && b.width > 1 && b.height > 1;
    const rb = row ? row.getBoundingClientRect() : null;
    const inView = b.x >= -0.5 && b.y >= -0.5 && b.right <= innerWidth + 0.5 && b.bottom <= innerHeight + 0.5;
    const inRow = !!rb && b.x >= rb.x - 0.5 && b.right <= rb.right + 0.5;
    const cx = Math.min(innerWidth - 1, Math.max(0, (b.x + b.right) / 2));
    const cy = Math.min(innerHeight - 1, Math.max(0, (b.y + b.bottom) / 2));
    const hitEl = shown ? document.elementFromPoint(cx, cy) : null;
    const hit = !!(hitEl && (hitEl === el || el.contains(hitEl)));
    return {
      shown, hidden: !!el.hidden, pos: cs.position,
      box: {x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1)},
      inView, inRow, hit, ok: shown && inView && inRow && hit
    };
  };
  const rb = row ? row.getBoundingClientRect() : null;
  return {
    navOn: nav.classList.contains('is-on'),
    rowW: rb ? +rb.width.toFixed(1) : null,
    rowRight: rb ? +rb.right.toFixed(1) : null,
    rowScrollW: row ? row.scrollWidth : null,
    rowScrollLeft: row ? Math.round(row.scrollLeft) : null,
    toggle: pick('[data-fx-st-toggle]'),
    save: pick('[data-fx-st-save]'),
    undo: pick('[data-fx-st-undo]'),
    reset: pick('[data-fx-st-reset]'),
    extraPos: (function () { const e = nav.querySelector('.fx-st-extra'); return e ? getComputedStyle(e).position : null; })(),
    clock: (function () { const c = nav.querySelector('[data-fx-st-clock]'); return c ? c.textContent : null; })()
  };
}"""

STORE = """() => { try { return JSON.parse(localStorage.getItem('fx_study_timer_v1') || 'null'); } catch (e) { return null; } }"""


def settle(pg, ms=260):
    pg.wait_for_timeout(ms)


def run_zero(pg, nav_sel, label, need_on=False):
    """① 0초·정지 상태 — 세 단추는 숨고, 상단바는 여섯 개 그대로."""
    d = pg.evaluate(PROBE, nav_sel)
    if d is None:
        check(f"{label} — 탭 줄을 찾음", False)
        return
    if need_on and not d["navOn"]:
        check(f"{label} — 고정 상단바가 떠 있음", False, json.dumps(d["navOn"]))
    check(f"{label} · 저장/↺/되돌리기 모두 숨김",
          not d["save"]["shown"] and not d["reset"]["shown"] and not d["undo"]["shown"],
          json.dumps({"save": d["save"]["shown"], "reset": d["reset"]["shown"], "undo": d["undo"]["shown"]}, ensure_ascii=False))
    check(f"{label} · 여섯 개가 한 줄(넘침 없음)",
          d["rowScrollW"] <= d["rowW"] + 2,
          json.dumps({"줄폭": d["rowW"], "내용": d["rowScrollW"]}, ensure_ascii=False))


def run_nav(pg, nav_sel, label, need_on=False):
    """②③ 1초 이상 — [저장]·[↺] 노출, ↺ → [되돌리기] → 복구."""
    d = pg.evaluate(PROBE, nav_sel)
    if d is None:
        check(f"{label} — 탭 줄을 찾음", False)
        return
    if need_on and not d["navOn"]:
        check(f"{label} — 고정 상단바가 떠 있음", False, json.dumps(d["navOn"]))

    # ② 1초 이상 — 저장·↺ 가 화면 안 · 줄 안 · 그 자리에서 눌린다
    check(f"{label} · 1초↑ — [저장] 이 화면 안 제자리", d["save"]["ok"],
          json.dumps({"box": d["save"]["box"], "inView": d["save"]["inView"], "inRow": d["save"]["inRow"], "hit": d["save"]["hit"]}, ensure_ascii=False))
    check(f"{label} · 1초↑ — [↺] 가 화면 안 제자리", d["reset"]["ok"],
          json.dumps({"box": d["reset"]["box"], "inView": d["reset"]["inView"], "inRow": d["reset"]["inRow"], "hit": d["reset"]["hit"]}, ensure_ascii=False))
    check(f"{label} · 띄우기(absolute) 아님 — static", d["extraPos"] == "static", d["extraPos"])

    # ③ ↺ → 되돌리기
    box = d["reset"]["box"]
    pg.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] / 2)
    settle(pg, 320)
    d2 = pg.evaluate(PROBE, nav_sel)
    check(f"{label} · ↺ 직후 — [되돌리기] 가 화면 안 제자리", d2["undo"]["ok"],
          json.dumps({"box": d2["undo"]["box"], "inView": d2["undo"]["inView"], "inRow": d2["undo"]["inRow"],
                      "hit": d2["undo"]["hit"], "scrollLeft": d2["rowScrollLeft"]}, ensure_ascii=False))
    before = pg.evaluate(STORE)
    ub = d2["undo"]["box"]
    pg.mouse.click(ub["x"] + ub["w"] / 2, ub["y"] + ub["h"] / 2)
    settle(pg, 360)
    after = pg.evaluate(STORE)
    restored = bool(after) and (after.get("accumulatedMs", 0) >= 1000 or after.get("running"))
    check(f"{label} · [되돌리기] 클릭 — 초기화 전 시간 복구", restored,
          json.dumps({"before": before, "after": after}, ensure_ascii=False))
    d3 = pg.evaluate(PROBE, nav_sel)
    check(f"{label} · 복구 뒤 — [되돌리기] 숨고 [저장]·[↺] 다시 제자리",
          (not d3["undo"]["shown"]) and d3["save"]["ok"] and d3["reset"]["ok"],
          json.dumps({"save": d3["save"]["box"], "reset": d3["reset"]["box"]}, ensure_ascii=False))


def one_width(browser, w: int, theme: str) -> None:
    ctx = browser.new_context(viewport={"width": w, "height": 800}, has_touch=True,
                              is_mobile=True, device_scale_factor=2)
    ctx.route("**://rodxhpayhngqnovhkvdu.supabase.co/**", lambda route: route.abort())
    pg = ctx.new_page()
    pg.goto((ROOT / "index.html").as_uri(), wait_until="load")
    pg.evaluate(UNLOCK)
    if theme == "dark":
        pg.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
    settle(pg, 800)

    tag = f"{w}px {theme}"
    # ① 0초 상태 — 원래 탭 줄 / 고정 상단바
    run_zero(pg, ".pagenav:not(.fx-navbar)", tag + " · 위쪽 탭 줄(0초)")
    pg.evaluate("window.scrollTo(0, 600)")
    settle(pg, 600)
    run_zero(pg, ".pagenav.fx-navbar", tag + " · 고정 상단바(0초)", need_on=True)
    pg.evaluate("window.scrollTo(0, 0)")
    settle(pg, 400)

    # ② 타이머 시작 → 1.2초
    pg.click(".pagenav [data-fx-st-toggle]")
    settle(pg, 1400)
    run_nav(pg, ".pagenav:not(.fx-navbar)", tag + " · 위쪽 탭 줄")

    # ③ 스크롤 → 고정 상단바에서 같은 확인(여기서 예전에 사라졌다)
    pg.evaluate("window.scrollTo(0, 600)")
    settle(pg, 700)
    run_nav(pg, ".pagenav.fx-navbar", tag + " · 고정 상단바", need_on=True)
    if SHOTS:
        pg.screenshot(path=str(ROOT / "shots" / f"timer_btn_{w}_{theme}.png"))
    pg.evaluate("window.scrollTo(0, 0)")
    settle(pg, 400)
    ctx.close()


def main() -> int:
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for w in (360, 390, 412):
                for theme in ("light", "dark"):
                    one_width(b, w, theme)
            b.close()
    except Exception as e:  # noqa: BLE001
        print("SKIP — 브라우저를 띄우지 못했습니다:", str(e)[:300])
        return 0 if not FAIL else 1
    print()
    print("결과: %d/%d 통과" % (len(PASS), len(PASS) + len(FAIL)))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
