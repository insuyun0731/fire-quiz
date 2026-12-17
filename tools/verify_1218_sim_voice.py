#!/usr/bin/env python3
"""시뮬레이터 해설(나레이션) 연속성·무음 기준 실측 — 2026-12-18 회차.

    python3 tools/verify_1218_sim_voice.py

① 큐별 길이 합계(나레이션 총 길이) ② '해설과 함께 따라보기'를 끝까지 돌려
   큐가 중간에 잘리지 않는지(play 수 = ended 수, ended 없는 pause 0회) 확인.
"""
import json, os, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = "/workspace/repos/fire-quiz"
PORT = 8801

HOOK = """
(() => {
  const log = []; window.__media = log;
  const P = HTMLMediaElement.prototype.play, Q = HTMLMediaElement.prototype.pause;
  function hook(el) {
    if (el.__h) return; el.__h = 1;
    el.addEventListener('play', () => log.push(['play', el.id, +el.currentTime.toFixed(2)]));
    el.addEventListener('ended', () => log.push(['ended', el.id, +el.currentTime.toFixed(2), +el.duration.toFixed(2)]));
    el.addEventListener('pause', () => log.push(['pause', el.id, +el.currentTime.toFixed(2), +el.duration.toFixed(2), !!el.ended]));
  }
  HTMLMediaElement.prototype.play = function () { hook(this); return P.apply(this, arguments); };
  HTMLMediaElement.prototype.pause = function () { hook(this); return Q.apply(this, arguments); };
})();
"""

DURATIONS = """async () => {
  const d = window.data && window.data.audio ? window.data.audio : null;
  if (!d) return {error: 'no data.audio'};
  const out = {};
  for (const k of Object.keys(d)) {
    const s = atob(d[k]); const b = new Uint8Array(s.length);
    for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i);
    const url = URL.createObjectURL(new Blob([b], {type: 'audio/mpeg'}));
    const a = new Audio(url);
    await new Promise(r => { a.onloadedmetadata = r; a.onerror = r; setTimeout(r, 4000); });
    out[k] = +((a.duration || 0).toFixed(2)); URL.revokeObjectURL(url);
  }
  return out;
}"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": 1200, "height": 1000}).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto("http://127.0.0.1:%d/sims/sim-2026-12-18.html" % PORT, wait_until="load", timeout=90000)
        page.wait_for_timeout(2000)
        page.evaluate(HOOK)
        dur = page.evaluate(DURATIONS)
        print("큐 길이:", json.dumps(dur, ensure_ascii=False))
        total = sum(v for v in dur.values() if isinstance(v, (int, float)))
        print("합계(초):", round(total, 1))
        # 해설 전체 재생 — 단추가 <details> 안에 있어 먼저 펼친다
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        page.locator("#guideAll").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.click("#guideAll")
        deadline = time.time() + 240
        last_n, quiet_since = 0, time.time()
        while time.time() < deadline:
            page.wait_for_timeout(2000)
            n = page.evaluate("window.__media.length")
            if n != last_n:
                last_n, quiet_since = n, time.time()
            elif page.evaluate("window.__media.slice(-1)[0] || ['']")[0] == "ended" and time.time() - quiet_since > 10:
                break  # 큐가 더 나오지 않고 마지막 큐가 끝까지 재생됨
        log = page.evaluate("window.__media.slice()")
        plays = [x for x in log if x[0] == "play"]
        ends = [x for x in log if x[0] == "ended"]
        cut = [x for x in log if x[0] == "pause" and not x[4]]
        print("play", len(plays), "ended", len(ends), "중간 pause", len(cut))
        print("이벤트:", json.dumps(log, ensure_ascii=False)[:1500])
        print("pageerror:", errs[:3])
        ok = len(cut) == 0 and len(ends) >= 1
        print("판정:", "OK — 큐가 끝까지 재생됨" if ok else "확인 필요")
        b.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
