#!/usr/bin/env python3
"""2026-12-17 제21장(간이·ESFR) 교안·시뮬레이터 실렌더 검증.

    python3 tools/verify_1217.py <out_dir>

① study.html — 400·760·1120·1480px × 라이트·다크
   · 회차 칩(2026-12-17 · 목 + 회차 제목), 상단 탭 라벨, 가로 넘침 없음
   · 풀와이드: .container·패널 폭이 화면 폭을 그대로 쓰는지
   · 패널 6절(s211~s216)·시뮬 ① ② 존재, 기준 수치 표기(2개·10분 / 5개·20분 / 12개·60분 / 914 ㎜ / 385.533·128.511·514.044)
② sims/sim-2026-12-17.html — 시뮬레이터 상시 기준 3가지
   · 소리 OFF 완전 무음: 재생·단계 진행·모드 전환·프리셋·소리 켰다 끄기 뒤에도 Audio 가 재생되지 않음(요소 정지 + play 호출 0)
   · 나레이션 끊김 금지: 작동 음성 켜고 ESFR 사례 끝까지 — 큐의 모든 클립이 끝까지 재생(play 수 = ended 수, 중간 pause 없음)
   · 설비별 방수·방출 시간 규격 일치: 간이 2개·10분=1,000 L / 5개·20분=5,000 L / ESFR 12개·60분=385.533 ㎥·옥상 1/3
"""
import os
import sys
import json
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8797
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", "shots_1217")

# 미디어 요소는 문서에 붙지 않으므로(new Audio) 문서 캡처로는 이벤트가 안 온다 —
# play() 를 감싸 그 요소에 직접 ended/play/pause 를 건다.
AUDIO_HOOK = """
(() => {
  const log = []; window.__audioLog = log;
  const P = HTMLMediaElement.prototype.play, Q = HTMLMediaElement.prototype.pause;
  const tag = el => (el.id || 'audio') + (el.getAttribute('src') ? '' : '');
  function hook(el) {
    if (el.__fxHooked) return; el.__fxHooked = 1;
    el.addEventListener('play', () => log.push(['play', tag(el), +el.currentTime.toFixed(2)]));
    el.addEventListener('ended', () => log.push(['ended', tag(el), +el.currentTime.toFixed(2), +el.duration.toFixed(2)]));
    el.addEventListener('pause', () => log.push(['pause', tag(el), +el.currentTime.toFixed(2), +el.duration.toFixed(2), !!el.ended]));
    el.addEventListener('error', () => log.push(['error', tag(el), el.error && el.error.code]));
  }
  HTMLMediaElement.prototype.play = function () {
    hook(this); log.push(['call-play', tag(this)]);
    return P.apply(this, arguments);
  };
  HTMLMediaElement.prototype.pause = function () { hook(this); return Q.apply(this, arguments); };
})();
"""

AUTH_HOOK = "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+86400000}));}catch(e){}" % PASS_HASH


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


STUDY_AUDIT = """() => {
    const de = document.documentElement;
    const q = s => document.querySelector(s);
    const box = el => el ? {w: Math.round(el.getBoundingClientRect().width),
                            l: Math.round(el.getBoundingClientRect().left),
                            mw: getComputedStyle(el).maxWidth} : null;
    const panel = q('.round-panel[data-round-id="2026-12-17"]');
    const over = [];
    document.querySelectorAll('main *').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > innerWidth + 1.5) over.push((el.id ? '#'+el.id : el.className || el.tagName).toString().slice(0,48) + ':' + Math.round(r.right));
    });
    const tabs = [...document.querySelectorAll('.topbar [data-nav], .topbar nav a, .topbar .nav-badge, .topbar .nav-tab')]
      .map(a => ({t: (a.textContent || '').trim(), clipped: a.scrollWidth > a.clientWidth + 1, w: Math.round(a.getBoundingClientRect().width)}))
      .filter(a => a.t);
    return {
      innerWidth, scrollWidth: de.scrollWidth, bodyScroll: document.body.scrollWidth,
      container: box(q('main.container')),
      panel: box(panel),
      card: box(panel ? panel.querySelector(':scope > .card') : null),
      panelVisible: panel ? getComputedStyle(panel).display !== 'none' : false,
      secs: panel ? panel.querySelectorAll('section.ch-sec').length : 0,
      secIds: panel ? [...panel.querySelectorAll('section.ch-sec')].map(s => s.id) : [],
      sims: panel ? panel.querySelectorAll('.pw-sim').length : 0,
      chips: [...document.querySelectorAll('#roundChips .round-chip')].map(c => ({
        label: (c.querySelector('.rt-t') ? c.dataset.round : c.textContent).trim(),
        round: c.dataset.round || '', title: (c.querySelector('.rt-t') || {}).textContent || '',
        active: c.classList.contains('active') || c.classList.contains('on')})),
      tabs, overflow: over.slice(0, 6), overflowCount: over.length,
      title: document.title
    };
}"""


def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    base = "http://127.0.0.1:%d" % PORT
    report = {"study": [], "sim": {}, "problems": [], "notes": []}

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── ① 교안 ────────────────────────────────────────────────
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
                a = page.evaluate(STUDY_AUDIT)
                a.update({"width": width, "theme": theme, "errors": errs[:4]})
                # 넓은 화면에서는 .ch-sec{content-visibility:auto} 라 화면 밖 절이 innerText 에서 빠진다
                # → 본문 존재는 textContent 로 보고, 대표 수치는 화면에 그려질 때까지 스크롤해 확인한다
                body = page.evaluate("document.body.textContent")
                a["needles"] = {n: (n in body) for n in ("2개", "10분", "5개", "20분", "12개", "60분", "914", "385.533", "128.511", "514.044")}
                page.evaluate("document.querySelector('#sk2Roof').scrollIntoView({block:'center'})")
                page.wait_for_timeout(500)
                a["visibleNums"] = page.evaluate("""() => {
                    const t = id => { const e = document.getElementById(id); if (!e) return null;
                        const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
                        return {txt: e.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), vis: cs.visibility, disp: cs.display}; };
                    return {roof: t('sk2Roof'), total: t('sk2Total'), need: t('sk2Need')};
                }""")
                page.screenshot(path=os.path.join(OUT, "study-%d-%s-sk2.png" % (width, theme)))
                vn = a["visibleNums"]
                for key, want in (("roof", "128.511"), ("total", "514.044")):
                    cell = vn.get(key) or {}
                    if cell.get("txt") != want or not cell.get("w") or cell.get("vis") != "visible":
                        report["problems"].append("study %d/%s %s 칸 %s" % (width, theme, key, cell))
                if a["scrollWidth"] > width + 1:
                    report["problems"].append("study %d/%s 가로 넘침 %d" % (width, theme, a["scrollWidth"]))
                if a["overflowCount"]:
                    report["problems"].append("study %d/%s 넘친 요소 %s" % (width, theme, a["overflow"][:3]))
                if a["secs"] != 6:
                    report["problems"].append("study %d/%s 절 %d개" % (width, theme, a["secs"]))
                if not a["panelVisible"]:
                    report["problems"].append("study %d/%s 오늘 패널이 기본으로 안 보임" % (width, theme))
                if not any(c["round"] == "2026-12-17" for c in a["chips"]):
                    report["problems"].append("study %d/%s 회차 칩에 2026-12-17 없음" % (width, theme))
                if a["sims"] < 2:
                    report["problems"].append("study %d/%s 시뮬 %d개" % (width, theme, a["sims"]))
                missing = [k for k, v in a["needles"].items() if not v]
                if missing:
                    report["problems"].append("study %d/%s 기준 수치 표기 없음 %s" % (width, theme, missing))
                if errs:
                    report["problems"].append("study %d/%s 콘솔오류 %s" % (width, theme, errs[:2]))
                report["study"].append(a)
                name = "study-%d-%s" % (width, theme)
                page.locator('.round-panel[data-round-id="2026-12-17"] .ch-cover').first.screenshot(
                    path=os.path.join(OUT, name + "-cover.png"))
                if width in (400, 1480):
                    page.screenshot(path=os.path.join(OUT, name + "-top.png"))
                    el = page.locator("#sk1Cv")
                    if el.count():
                        el.first.scroll_into_view_if_needed()
                        page.wait_for_timeout(700)
                        page.screenshot(path=os.path.join(OUT, name + "-sim1.png"))
                ctx.close()

        # ── ② 시뮬레이터 ─────────────────────────────────────────
        for width in (400, 1200):
            ctx = browser.new_context(viewport={"width": width, "height": 1000}, device_scale_factor=2)
            ctx.add_init_script(AUDIO_HOOK)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            page.goto(base + "/sims/sim-2026-12-17.html", wait_until="load", timeout=90000)
            page.wait_for_function("window.sim17View && window.sim17View().available", timeout=60000)
            page.wait_for_timeout(1200)
            sim = {"width": width, "errors": []}

            # (a) 소리 OFF — 기본 상태에서 재생·단계·모드·프리셋을 모두 돌린다
            page.click("#play")
            page.wait_for_timeout(2500)
            for _ in range(4):
                page.click("#next")
                page.wait_for_timeout(400)
            page.click("#play")
            page.wait_for_timeout(500)
            for preset in ("edge", "fault", "normal"):
                page.click('[data-preset="%s"]' % preset)
                page.wait_for_timeout(350)
            for mode in page.query_selector_all("[data-mode]"):
                mode.click()
                page.wait_for_timeout(350)
            page.click("#play")
            page.wait_for_timeout(1500)
            silent_log = page.evaluate("window.__audioLog.slice()")
            silent_view = page.evaluate("window.sim17View()")
            # 소리 단추가 실제로 소리를 내는지(켬) → 바로 끄면 아무 것도 남지 않아야 한다
            page.click("#sound")
            page.wait_for_timeout(500)
            on_view = page.evaluate("window.sim17View()")
            page.click("#sound")
            page.wait_for_timeout(700)
            v = page.evaluate("window.sim17View()")
            sim["soundOn"] = {"fxPlaying": on_view.get("fxPlaying"), "fxTime": on_view.get("fxTime")}
            log = page.evaluate("window.__audioLog")
            live = page.evaluate("""() => [...document.querySelectorAll('audio')].map(a => ({paused: a.paused, t: +a.currentTime.toFixed(2), vol: a.volume}))""")
            sim["soundOff"] = {
                "silentFxStarted": silent_view.get("fxStarted"), "silentBgStarted": silent_view.get("bgStarted"),
                "fxStarted": v.get("fxStarted"), "bgStarted": v.get("bgStarted"),
                "fxPlaying": v.get("fxPlaying"), "bgPlaying": v.get("bgPlaying"),
                "callPlaySilentPhase": len([x for x in silent_log if x[0] == "call-play"]),
                "callPlayAll": len([x for x in log if x[0] == "call-play"]),
                "audiblePlays": [x for x in log if x[0] == "play"],
                "audioEls": live,
                "voice": page.evaluate("window.s17Voice()"),
                "narrationEnabled": page.evaluate("window.r12Actions().enabled"),
            }
            if sim["soundOff"]["callPlaySilentPhase"]:
                report["problems"].append("sim %d 소리 OFF 무음 구간에 play 호출 %d" % (width, sim["soundOff"]["callPlaySilentPhase"]))
            if sim["soundOff"]["silentFxStarted"] or sim["soundOff"]["silentBgStarted"]:
                report["problems"].append("sim %d 소리 OFF 무음 구간에 테스트음/배경음 %s" % (width, {k: sim["soundOff"][k] for k in ("silentFxStarted", "silentBgStarted")}))
            if not sim.get("soundOn", {}).get("fxPlaying"):
                report["problems"].append("sim %d 소리 켬 단추가 소리를 내지 않음 %s" % (width, sim.get("soundOn")))
            if any(not a["paused"] for a in live):
                report["problems"].append("sim %d 소리 OFF 인데 audio 요소가 재생 중" % width)
            if sim["soundOff"]["voice"]["playing"] or sim["soundOff"]["narrationEnabled"]:
                report["problems"].append("sim %d 소리 OFF 인데 해설/작동음성이 켜져 있음" % width)

            # (b) 나레이션 — 작동 음성 켜고 ESFR 사례를 끝까지
            page.evaluate("window.__audioLog.length = 0")
            page.click('[data-mode="esfr"]')
            page.wait_for_timeout(350)
            auto = page.query_selector("[data-r12-auto]")
            if not auto:
                report["problems"].append("sim %d 작동 음성 토글 없음" % width)
            else:
                auto.click()
                page.wait_for_timeout(350)
            page.click("#play")
            t0 = time.time()
            while time.time() - t0 < 90:
                st = page.evaluate("window.r12Actions()")
                if not st["active"] and not st["queued"] and len(st["played"]) >= 5:
                    break
                page.wait_for_timeout(800)
            st = page.evaluate("window.r12Actions()")
            nlog = page.evaluate("window.__audioLog")
            plays = [x for x in nlog if x[0] == "play"]
            ends = [x for x in nlog if x[0] == "ended"]
            cuts = [x for x in nlog if x[0] == "pause" and not x[4]]
            sim["narration"] = {"played": st["played"], "queued": st["queued"], "active": st["active"],
                                "events": st["events"], "plays": len(plays), "ends": len(ends),
                                "cuts": cuts[:5], "endsAt": [x[2] for x in ends],
                                "state": page.evaluate("document.getElementById('r12ActionState').textContent")}
            if len(plays) != len(ends):
                report["problems"].append("sim %d 나레이션 %d회 재생 · %d회 정상 종료(끊김 의심) %s" % (width, len(plays), len(ends), sim["narration"]["endsAt"]))
            if cuts:
                report["problems"].append("sim %d 나레이션 중간 pause %s" % (width, cuts[:3]))
            if st["queued"]:
                report["problems"].append("sim %d 나레이션 큐가 남음 %s" % (width, st["queued"]))
            if len(st["played"]) < 5:
                report["problems"].append("sim %d 나레이션 재생 기록 %s" % (width, st["played"]))
            page.screenshot(path=os.path.join(OUT, "sim-%d-narration.png" % width))

            # (c) 시간 규격 — 화면 표기와 계산값을 함께 읽는다
            page.evaluate("window.r12StopAuto && window.r12StopAuto()")
            page.click('[data-r12-auto]') if page.query_selector('[data-r12-auto][aria-pressed="true"]') else None
            specs = {}
            for mode, preset in (("simple", "normal"), ("simple", "edge"), ("esfr", "normal")):
                page.click('[data-mode="%s"]' % mode)
                page.wait_for_timeout(250)
                page.click('[data-preset="%s"]' % preset)
                page.wait_for_timeout(300)
                # 방수 단계까지 진행해 시간 표기를 읽는다
                for _ in range(9):
                    page.click("#next")
                    page.wait_for_timeout(120)
                frame = page.evaluate("""() => {
                    const s = window.sim17View();
                    const g = id => (document.getElementById(id) || {}).textContent || '';
                    return {m: s.m, at: s.at, water: s.water, heads: s.heads,
                            wtLabel: g('wtLabel'), wtAmount: g('wtAmount'), detail: g('wtDetail'),
                            tag: (document.querySelector('.pw-sim .pw-tag') || {}).textContent || '',
                            mode: g('modeTitle')};
                }""")
                specs[mode + "-" + preset] = frame
                page.click("#reset")
                page.wait_for_timeout(250)
            es = page.evaluate("window.esfrDesignSnapshot()")
            sim["specs"] = specs
            sim["esfrDesign"] = {k: es.get(k) for k in ("H", "S", "ceiling", "branch", "head", "area", "span", "clearance", "minPressure", "degree")}
            sim["textHas"] = {n: (n in page.evaluate("document.body.innerText")) for n in ("12개", "60분", "914", "1/3")}

            s1 = specs["simple-normal"]["water"] or {}
            s2 = specs["simple-edge"]["water"] or {}
            e1 = specs["esfr-normal"]["water"] or {}
            sim["ruleChecks"] = {"simpleNormal": s1, "simpleEdge": s2, "esfr": e1,
                                 "detailNormal": specs["simple-normal"]["detail"][:160],
                                 "detailEdge": specs["simple-edge"]["detail"][:160],
                                 "detailEsfr": specs["esfr-normal"]["detail"][:160]}
            if s1.get("n") != 2 or abs((s1.get("need") or 0) - 1000) > 1:
                report["problems"].append("sim %d 간이 일반(2개·10분) 수원 %s" % (width, {k: s1.get(k) for k in ("n", "q", "need", "have")}))
            if s2.get("n") != 5 or abs((s2.get("need") or 0) - 5000) > 1:
                report["problems"].append("sim %d 간이 조건(5개·20분) 수원 %s" % (width, {k: s2.get(k) for k in ("n", "q", "need", "have")}))
            if e1.get("n") != 12 or abs((e1.get("need") or 0) - 385532.94) > 3:
                report["problems"].append("sim %d ESFR(12개·60분) 수원 %s" % (width, {k: e1.get(k) for k in ("n", "q", "need", "have")}))
            if "+10.0분" not in specs["simple-normal"]["detail"]:
                report["problems"].append("sim %d 간이 일반 방수 기준 표기 %r" % (width, specs["simple-normal"]["detail"][:80]))
            if "+20.0분" not in specs["simple-edge"]["detail"]:
                report["problems"].append("sim %d 간이 조건 방수 기준 표기 %r" % (width, specs["simple-edge"]["detail"][:80]))
            if "+60.0분" not in specs["esfr-normal"]["detail"]:
                report["problems"].append("sim %d ESFR 방수 기준 표기 %r" % (width, specs["esfr-normal"]["detail"][:80]))
            if errs:
                report["problems"].append("sim %d 콘솔오류 %s" % (width, errs[:2]))
            sim["errors"] = errs[:5]
            report["sim"][str(width)] = sim
            page.screenshot(path=os.path.join(OUT, "sim-%d-top.png" % width))
            ctx.close()

        browser.close()
    httpd.shutdown()
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report["problems"], ensure_ascii=False, indent=1) if report["problems"] else "PROBLEMS: none")
    print("out:", OUT)


if __name__ == "__main__":
    main()
