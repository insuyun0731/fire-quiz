#!/usr/bin/env python3
"""학습동선·오늘 체크리스트·오답 노트 3종 검증 (2026-12-16)

    python3 tools/verify_3features.py [out_dir]

· 3뷰포트: 갤탭 S10 울트라 가로 1480×925 · 세로 925×1480 · 폰 390×844
· home.html · study.html · index.html · pe.html
· 보는 것: 콘솔/페이지 에러 0, 가로 넘침 0, 새 요소의 실제 배치(스크린샷),
  오답 노트(빈 상태·데이터 있는 상태), 복습 줄·체크리스트 상호작용
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8793
AUTH_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


VIEWPORTS = [
    ("tab-land", 1480, 925),
    ("tab-port", 925, 1480),
    ("phone", 390, 844),
]
PAGES = ["home.html", "study.html", "index.html", "pe.html"]

SEED = r"""
(function(){
  var now = Date.now();
  function q(id, section, ref, prompt, ans, ts) {
    return {key: "2026-12-16 오후::" + id, round: "2026-12-16 오후", id: id, ts: ts,
      ref: ref, studySection: section, type: "blank", prompt: prompt,
      userAnswerText: ans, userAns: ans};
  }
  var quizWrong = [
    q(6, "20.2", "국소방출이 방호 범위로 잡는 거리", "국소방출방식에서 방호대상물의 각 부분에서 ( ) m 떨어진 곳", "0.5", now - 1000),
    q(10, "20.3", "개구부 가산량과 체적 단가의 비", "개구부 면적 1 ㎡당 가산량을 체적 1 ㎡당 약제량으로 나누면", "보정", now - 2000),
    q(11, "20.3", "벽면적비가 커질 때 단위량의 방향", "벽면적비가 커지면 단위량은", "늘어난다", now - 3000),
    q(1, "20.1", "분말이 화점에서 불꽃을 끊는 세 작용", "화점에 직접 도달한 분말이 불꽃을 끊는 작용", "물의 냉각", now - 4000)
  ];
  var peWrong = [
    q(4, "20.4", "정압작동장치의 역할", "정압작동장치는 무엇을 여는가", "일제개방", now - 5000),
    q(9, "20.1", "분말의 비표면적 관계", "단위 질량당 표면적은 지름에", "비례", now - 6000)
  ];
  var history = [
    {round: "2026-12-16 오후", score: 24, total: 30, ts: now - 1000, spentSec: 700},
    {round: "2026-12-15 오후", score: 21, total: 30, ts: now - 86400000, spentSec: 800}
  ];
  try {
    localStorage.setItem("fire_quiz_wrong_v1", JSON.stringify(quizWrong));
    localStorage.setItem("fire_pe_wrong_v1", JSON.stringify(peWrong));
    localStorage.setItem("fire_quiz_history_v1", JSON.stringify(history));
    localStorage.setItem("fire_pe_history_v1", JSON.stringify(history));
  } catch (e) {}
})();
"""


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/verify-3features"
    os.makedirs(out, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    report = {"views": [], "problems": []}
    base = "http://127.0.0.1:%d/" % PORT
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vname, w, hgt in VIEWPORTS:
            for page_name in PAGES:
                for state in ("seed", "empty"):
                    ctx = browser.new_context(viewport={"width": w, "height": hgt}, device_scale_factor=1)
                    ctx.add_init_script(
                        "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}"
                        % AUTH_HASH
                    )
                    if state == "seed":
                        ctx.add_init_script(SEED)
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
                    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
                    missing = []
                    page.on("response", lambda r: missing.append(r.url) if r.status == 404 else None)
                    url = base + page_name
                    page.goto(url, wait_until="load")
                    page.wait_for_timeout(1600)
                    info = page.evaluate(
                        """() => ({
                            sw: document.documentElement.scrollWidth,
                            iw: window.innerWidth,
                            h: document.body.scrollHeight,
                            dark: !!document.documentElement.dataset.theme,
                            next: document.querySelectorAll('.fx5-next').length,
                            checks: document.querySelectorAll('#hmItems .hm-ck').length,
                            rev: document.querySelectorAll('#hmRevList .hm-rev-row').length,
                            weakBtn: document.querySelectorAll('[data-fx-weak-open]').length,
                            badge: (document.getElementById('wrongCountBadge')||{}).textContent || ''
                        })"""
                    )
                    tag = "%s-%s-%s" % (page_name.replace(".html", ""), vname, state)
                    page.screenshot(path=os.path.join(out, tag + ".png"), full_page=False)
                    if page_name == "home.html":
                        page.screenshot(path=os.path.join(out, tag + "-full.png"), full_page=True)
                    if page_name == "study.html":
                        el = page.query_selector(".round-panel:not(.hidden) .fx5-next")
                        if el:
                            el.scroll_into_view_if_needed()
                            page.wait_for_timeout(250)
                            page.screenshot(path=os.path.join(out, tag + "-next.png"))
                    # 오답 노트 패널
                    scope_page = page_name in ("home.html", "index.html", "pe.html")
                    if scope_page:
                        opened = page.evaluate(
                            """() => { const b = document.querySelector('[data-fx-weak-open]');
                                 if (!b) return false; b.click(); return true; }"""
                        )
                        page.wait_for_timeout(1200)
                        modal = page.evaluate(
                            """() => { const r = document.getElementById('fxwnRoot');
                                 if (!r || r.hidden) return null;
                                 const p = r.querySelector('.fxwn-panel');
                                 const bb = p ? p.getBoundingClientRect() : null;
                                 return {units: r.querySelectorAll('.fxwn-unit').length,
                                         items: r.querySelectorAll('.fxwn-item').length,
                                         empty: !!r.querySelector('.fxwn-empty'),
                                         w: bb ? Math.round(bb.width) : 0,
                                         h: bb ? Math.round(bb.height) : 0,
                                         overflowX: p ? p.scrollWidth - p.clientWidth : 0}; }"""
                        )
                        page.screenshot(path=os.path.join(out, tag + "-weak.png"))
                        if opened and not modal:
                            report["problems"].append(tag + ": 약점 노트가 열리지 않음")
                        if modal and modal["overflowX"] > 0:
                            report["problems"].append(tag + ": 약점 노트 가로 넘침 %s" % modal["overflowX"])
                        info["weak"] = modal
                    if page_name == "study.html" and info["next"] == 0:
                        report["problems"].append(tag + ": 교안 끝 바로가기(.fx5-next) 없음")
                    if page_name == "home.html":
                        if info["checks"] != 5:
                            report["problems"].append(tag + ": 체크리스트 %s줄" % info["checks"])
                        if info["rev"] != 2:
                            report["problems"].append(tag + ": 복습 줄 %s개" % info["rev"])
                    if info["sw"] - info["iw"] > 1:
                        report["problems"].append(tag + ": 가로 넘침 %s px" % (info["sw"] - info["iw"]))
                    info["404"] = sorted(set(missing))
                    errs = [e for e in errs if "favicon" not in e.lower() and "404" not in e]
                    if errs:
                        report["problems"].append(tag + ": " + " | ".join(errs[:4]))
                    report["views"].append(dict(tag=tag, page=page_name, view=vname, state=state, **info))
                    ctx.close()
        browser.close()
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps({"views": len(report["views"]), "problems": report["problems"]}, ensure_ascii=False, indent=1))
    return 0 if not report["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
