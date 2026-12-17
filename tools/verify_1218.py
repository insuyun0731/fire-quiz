#!/usr/bin/env python3
"""2026-12-18 제1장 「연소의 성질」 교안·시뮬레이터 실렌더 검증.

    python3 tools/verify_1218.py <out_dir>

① study.html — 400·760·1120·1480px × 라이트·다크
   · 오늘(2026-12-18) 패널 기본 표시, 6절(s101~s106), 삽화 6컷 실제 로드(naturalWidth>0)
   · 가로 넘침 없음, 풀와이드에서 패널이 화면 폭을 그대로 쓰는지, 상단 탭 라벨
   · 이동 버튼 3곳이 sims/sim-2026-12-18.html 을 가리키는지
② sims/sim-2026-12-18.html — 로드·콘솔 오류 없음, 소리 OFF 에서 Audio play 호출 0
"""
import os, sys, json, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = "/workspace/repos/fire-quiz"
PORT = 8799
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/d1218/shots"

AUTH_HOOK = "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}" % PASS_HASH

AUDIO_HOOK = """
(() => {
  const log = []; window.__audioLog = log;
  const P = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { log.push(['play', (this.id||'audio')]); return P.apply(this, arguments); };
})();
"""

STUDY_AUDIT = """() => {
    const de = document.documentElement;
    const q = s => document.querySelector(s);
    const box = el => el ? {w: Math.round(el.getBoundingClientRect().width), l: Math.round(el.getBoundingClientRect().left), mw: getComputedStyle(el).maxWidth} : null;
    const panel = q('.round-panel[data-round-id="2026-12-18"]');
    const over = [];
    if (panel) panel.querySelectorAll('*').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > innerWidth + 1.5) over.push((el.id ? '#'+el.id : el.className || el.tagName).toString().slice(0,48) + ':' + Math.round(r.right));
    });
    const tabs = [...document.querySelectorAll('.topbar [data-nav], .topbar nav a, .topbar .nav-tab, .topbar .nav-badge')]
      .map(a => ({t: (a.textContent || '').trim().replace(/\\s+/g,' '), clipped: a.scrollWidth > a.clientWidth + 1}))
      .filter(a => a.t);
    const imgs = panel ? [...panel.querySelectorAll('img')].map(i => ({src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight, complete: i.complete})) : [];
    return {
      innerWidth, scrollWidth: de.scrollWidth,
      container: box(q('main.container')), panel: box(panel),
      card: box(panel ? panel.querySelector(':scope > .card') : null),
      panelVisible: panel ? getComputedStyle(panel).display !== 'none' : false,
      secIds: panel ? [...panel.querySelectorAll('section.ch-sec')].map(s => s.id) : [],
      canvas: panel ? panel.querySelectorAll('canvas').length : -1,
      imgs, overflow: over.slice(0, 6), overflowCount: over.length,
      simLinks: panel ? [...panel.querySelectorAll('a.sim-jump')].map(a => a.getAttribute('href')) : [],
      chips: [...document.querySelectorAll('#roundChips .round-chip')].map(c => ({round: c.dataset.round || '', active: c.classList.contains('active') || c.classList.contains('on')})),
      tabs, title: document.title
    };
}"""

NEEDLES = ["세 조건", "연쇄반응", "자연발화", "연소범위", "이론공기량", "10.056", "13.87", "2,327", "그을음"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    base = "http://127.0.0.1:%d" % PORT
    report = {"study": [], "sim": [], "problems": [], "notes": []}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (400, 760, 1120, 1480):
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": width, "height": 920}, device_scale_factor=2)
                ctx.add_init_script(AUTH_HOOK)
                ctx.add_init_script("try{localStorage.setItem('fx_theme','%s');}catch(e){}" % theme)
                page = ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
                page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
                page.goto(base + "/study.html", wait_until="load", timeout=60000)
                page.wait_for_timeout(1800)
                # loading="lazy" 삽화는 화면에 들어와야 받는다 — 패널을 끝까지 훑어 모두 받게 한다
                page.evaluate("""async () => {
                    const p = document.querySelector('.round-panel[data-round-id=\"2026-12-18\"]');
                    if (!p) return;
                    const top = p.getBoundingClientRect().top + scrollY;
                    for (let y = top; y < top + p.scrollHeight; y += 600) {
                        scrollTo(0, y);
                        await new Promise(r => setTimeout(r, 90));
                    }
                    await Promise.all([...p.querySelectorAll('img')].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
                    scrollTo(0, 0);
                }""")
                page.wait_for_timeout(800)
                a = page.evaluate(STUDY_AUDIT)
                a.update({"width": width, "theme": theme, "errors": errs[:4]})
                body = page.evaluate("document.body.textContent")
                a["needles"] = {n: (n in body) for n in NEEDLES}
                tag = "study %d/%s" % (width, theme)
                if a["scrollWidth"] > width + 1:
                    report["problems"].append("%s 가로 넘침 %d" % (tag, a["scrollWidth"]))
                if a["overflowCount"]:
                    report["problems"].append("%s 넘친 요소 %s" % (tag, a["overflow"][:3]))
                if not a["panelVisible"]:
                    report["problems"].append("%s 오늘 패널 미표시" % tag)
                if a["secIds"] != ["s101", "s102", "s103", "s104", "s105", "s106"]:
                    report["problems"].append("%s 절 %s" % (tag, a["secIds"]))
                if a["canvas"] != 0:
                    report["problems"].append("%s 패널 안 canvas %d" % (tag, a["canvas"]))
                bad = [i for i in a["imgs"] if not i["w"]]
                if len(a["imgs"]) != 6 or bad:
                    report["problems"].append("%s 삽화 %d컷 · 미로드 %s" % (tag, len(a["imgs"]), [i["src"] for i in bad]))
                if [h for h in a["simLinks"] if h != "sims/sim-2026-12-18.html"]:
                    report["problems"].append("%s 이동 버튼 %s" % (tag, a["simLinks"]))
                missing = [k for k, v in a["needles"].items() if not v]
                if missing:
                    report["problems"].append("%s 본문 수치 누락 %s" % (tag, missing))
                if not any(c["round"] == "2026-12-18" for c in a["chips"]):
                    report["problems"].append("%s 회차 칩에 2026-12-18 없음" % tag)
                if errs:
                    report["problems"].append("%s 콘솔오류 %s" % (tag, errs[:2]))
                if width == 1480 and a["panel"] and a["innerWidth"] - a["panel"]["w"] > 40:
                    report["notes"].append("%s 풀와이드 패널 폭 %s (innerWidth %d)" % (tag, a["panel"], a["innerWidth"]))
                page.locator('.round-panel[data-round-id="2026-12-18"]').first.screenshot(path=os.path.join(OUT, "panel-%d-%s.png" % (width, theme)))
                if width in (400, 1480):
                    page.screenshot(path=os.path.join(OUT, "top-%d-%s.png" % (width, theme)))
                    # 삽화 1-5 (피난 도해) 화면 캡처 — 라이트만
                    if theme == "light":
                        img = page.locator('.round-panel[data-round-id="2026-12-18"] img[src*="i1-5"]').first
                        img.scroll_into_view_if_needed()
                        page.wait_for_timeout(500)
                        img.screenshot(path=os.path.join(OUT, "fig1-5-%d.png" % width))
                report["study"].append(a)
                ctx.close()

        # 시뮬레이터 기본 로드 + 소리 OFF 무음
        for width in (400, 1200):
            ctx = browser.new_context(viewport={"width": width, "height": 1000}, device_scale_factor=2)
            ctx.add_init_script(AUDIO_HOOK)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            page.goto(base + "/sims/sim-2026-12-18.html", wait_until="load", timeout=90000)
            page.wait_for_timeout(2500)
            info = page.evaluate("""() => ({
                title: document.title,
                scrollWidth: document.documentElement.scrollWidth,
                canvases: document.querySelectorAll('canvas').length,
                buttons: document.querySelectorAll('button').length,
                headings: [...document.querySelectorAll('h2')].slice(0,8).map(h => h.textContent.trim().slice(0,40))
            })""")
            info.update({"width": width, "errors": errs[:4], "audio": page.evaluate("window.__audioLog.slice(0,10)")})
            if info["scrollWidth"] > width + 1:
                report["problems"].append("sim %d 가로 넘침 %d" % (width, info["scrollWidth"]))
            if info["audio"]:
                report["problems"].append("sim %d 소리 OFF 인데 play 호출 %s" % (width, info["audio"]))
            if errs:
                report["problems"].append("sim %d 콘솔오류 %s" % (width, errs[:2]))
            page.screenshot(path=os.path.join(OUT, "sim-%d.png" % width))
            report["sim"].append(info)
            ctx.close()
        browser.close()
    httpd.shutdown()

    print(json.dumps(report, ensure_ascii=False, indent=1)[:6000])
    print("\nPROBLEMS:", len(report["problems"]))
    for x in report["problems"]:
        print(" -", x)
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("\n요약")
    for a in report["study"]:
        print(" %d/%s panel=%s card=%s container=%s secs=%d imgs=%d tabs=%d chips=%d" % (
            a["width"], a["theme"], (a["panel"] or {}).get("w"), (a["card"] or {}).get("w"),
            (a["container"] or {}).get("w"), len(a["secIds"]), len(a["imgs"]), len(a["tabs"]), len(a["chips"])))
        print("    tabs:", [t["t"] for t in a["tabs"]])
    for s in report["sim"]:
        print(" sim %d: %s canvases=%d buttons=%d sw=%d audio=%s err=%s" % (
            s["width"], s["title"], s["canvases"], s["buttons"], s["scrollWidth"], s["audio"], s["errors"]))
    print(" notes:", report["notes"])


if __name__ == "__main__":
    main()
