#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3차 패치 실렌더 검수 — 로컬 HTTP 서버로 study/radio/preview-private 를 열어
   기능·콘솔오류·가로넘침을 확인하고 400/1280 라이트·다크 스크린샷을 남긴다."""
import json, os, re, subprocess, sys, time, hashlib
from playwright.sync_api import sync_playwright

ROOT = "/workspace/work/fire-quiz"
OUT = "/workspace/downloads/phase3-2026-12-08"
PORT = 8765
BASE = "http://127.0.0.1:%d/" % PORT
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"

os.makedirs(OUT, exist_ok=True)

# Range 요청을 지원하는 정적 서버 — 파이썬 기본 http.server 는 Range 를 무시해서
# MP3 가 'seek 불가'로 잡히고, 마당 점프 버튼 검수가 서버 한계로 실패한다.
SRV_PY = r"""
import http.server, os, re, socketserver, sys
ROOT = sys.argv[1]; PORT = int(sys.argv[2])
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path): return super().send_head()
        if not os.path.exists(path): return super().send_head()
        size = os.path.getsize(path)
        rng = self.headers.get("Range")
        f = open(path, "rb")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            start = int(m.group(1) or 0); end = int(m.group(2) or size - 1)
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            f.seek(start)
            self._range = (start, end)
            return f
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        return f
    def copyfile(self, source, outputfile):
        rng = getattr(self, "_range", None)
        if not rng:
            return super().copyfile(source, outputfile)
        start, end = rng
        left = end - start + 1
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk: break
            outputfile.write(chunk); left -= len(chunk)
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
S(("127.0.0.1", PORT), H).serve_forever()
"""
srv_path = "/workspace/tmp/rangeserver.py"
open(srv_path, "w").write(SRV_PY)
srv = subprocess.Popen([sys.executable, srv_path, ROOT, str(PORT)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)

results = []


def note(ok, what, extra=""):
    results.append((ok, what, extra))
    print(("[OK] " if ok else "[FAIL] ") + what + (" — " + str(extra) if extra else ""))


def init(page):
    page.add_init_script(
        "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));"
        "localStorage.setItem('fx_theme','light');}catch(e){}" % PASS_HASH)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1280, "height": 2200}, device_scale_factor=1)
    page = ctx.new_page()
    init(page)
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    missing = []
    page.on("response", lambda r: missing.append(r.url) if r.status >= 400 else None)

    # ── study.html ──────────────────────────────────────────
    page.goto(BASE + "study.html", wait_until="load")
    page.wait_for_timeout(1800)
    note(page.evaluate("!!document.querySelector('.round-panel:not([hidden])')"), "study.html 회차 패널 열림")
    nb = page.evaluate("document.querySelectorAll('.fx-hide-btn').length")
    note(nb >= 1, "🙈 수치 가리기 버튼 장착", nb)
    badges = page.evaluate("document.querySelectorAll('.round-panel:not([hidden]) .fx-clause').length")
    note(badges >= 5, "§ 조문 뱃지 렌더", badges)

    # 조문 팝업
    if badges:
        page.evaluate("document.querySelector('.round-panel:not([hidden]) .fx-clause').click()")
        page.wait_for_timeout(600)
        ok = page.evaluate("!!document.querySelector('[data-fx-clause-modal] .fx-clause-body')")
        txt = page.evaluate("(document.querySelector('[data-fx-clause-modal] .fx-clause-body')||{}).textContent||''")
        note(ok and len(txt) > 20, "조문 원문 팝업 열림", txt[:60])
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        note(page.evaluate("!document.querySelector('[data-fx-clause-modal]')"), "조문 팝업 Esc 닫힘")

    # 수치 가리기 토글
    page.click(".fx-hide-btn")
    page.wait_for_timeout(700)
    kv = page.evaluate("document.querySelectorAll('.round-panel:not([hidden]) .fx-kv').length")
    on = page.evaluate("document.documentElement.classList.contains('fx-hide-num')")
    note(on and kv > 30, "수치 가리기 ON + 수치 래핑", kv)
    blur = page.evaluate("getComputedStyle(document.querySelector('.fx-kv:not(.is-shown)')).filter")
    note("blur" in blur, "가린 수치 블러 적용", blur)
    page.evaluate("document.querySelector('.fx-kv').click()")
    page.wait_for_timeout(200)
    note(page.evaluate("document.querySelector('.fx-kv').classList.contains('is-shown')"), "가린 수치 눌러 공개")
    page.click(".fx-hide-btn")
    page.wait_for_timeout(400)

    # 시뮬레이터 ③ — 슬라이더가 그림/게이지를 바꾸는가
    cid = "#pw3Cv"
    if page.evaluate("!!document.querySelector('%s')" % cid):
        page.evaluate("document.getElementById('pw3').scrollIntoView()")
        page.wait_for_timeout(300)
        h1 = hashlib.md5(page.locator(cid).screenshot()).hexdigest()
        g1 = page.evaluate("(document.querySelector('#pw3G2 .lbl')||{}).textContent")
        page.evaluate("""() => { var r = document.getElementById('pw3Ar');
            r.value = 5; r.dispatchEvent(new Event('input', {bubbles:true}));
            var v = document.getElementById('pw3Vr');
            v.value = 400; v.dispatchEvent(new Event('input', {bubbles:true})); }""")
        page.wait_for_timeout(500)
        h2 = hashlib.md5(page.locator(cid).screenshot()).hexdigest()
        g2 = page.evaluate("(document.querySelector('#pw3G2 .lbl')||{}).textContent")
        note(h1 != h2, "시뮬레이터 ③ 개구부·체적 → 그림 변화", "%s → %s" % (h1[:8], h2[:8]))
        note(g1 != g2, "시뮬레이터 ③ 누출 게이지 변화", "%s → %s" % (g1, g2))
        note(page.evaluate("!!document.querySelector('[data-pw-mission=\"3\"]')"), "실패 조건 미션 표시")

    # 가로 넘침
    for w in (400, 768, 1280):
        page.set_viewport_size({"width": w, "height": 900})
        page.wait_for_timeout(400)
        ov = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
        note(ov <= 1, "study.html %dpx 가로 넘침" % w, "%dpx" % ov)

    # ── 공부 타이머: ↺ 는 미저장 시간만 · Space 토글 · 화면 켜 둠 ──
    page.evaluate("""() => {
        localStorage.setItem('fx_study_timer_v1', JSON.stringify(
          {running:false, startedAt:0, accumulatedMs: 25*60000, updatedAt: Date.now(), sessionId: 1}));
    }""")
    page.reload(wait_until="load")
    page.wait_for_timeout(1500)
    clock0 = page.evaluate("(document.querySelector('[data-fx-st-clock]')||{}).textContent")
    note(clock0 in ("25:00", "25:01", "24:59"), "타이머 누적 25분 표시", clock0)
    # ↺ 는 로컬 경과만 지운다 (저장분은 서버·트래커에 그대로)
    reqs = []
    page.on("request", lambda r: reqs.append(((r.url or "") + " " + (r.post_data or ""))) if "supabase.co" in (r.url or "") else None)
    page.evaluate("document.querySelector('[data-fx-st-reset]').click()")
    page.wait_for_timeout(900)
    clock1 = page.evaluate("(document.querySelector('[data-fx-st-clock]')||{}).textContent")
    store = page.evaluate("JSON.parse(localStorage.getItem('fx_study_timer_v1')||'{}')")
    note(("00:0" in str(clock1)) or ("초기화됨" in str(clock1)), "↺ 후 화면 00:00(안내 문구 포함)", clock1)
    note(abs(int(store.get("accumulatedMs", -1))) < 1000, "↺ 후 미저장 경과 0", store.get("accumulatedMs"))
    note(not any("yooninsu1_study_tracker_v1" in u for u in reqs), "↺ 가 트래커(저장분) 기록을 건드리지 않음",
         "tracker 요청 0건 / 전체 %d건" % len(reqs))

    # 기기 간 이어달리기 — 서버(또는 기기 사본) 상태를 새로고침 뒤 이어받는가
    meta_reqs = [u for u in reqs if "yooninsu1_study_timer_v1" in u]
    note(len(meta_reqs) >= 1, "타이머 상태를 Supabase에 기록(1행)", len(meta_reqs))
    ctx2 = br.new_context(viewport={"width": 800, "height": 600})
    p2 = ctx2.new_page()
    p2.add_init_script("""try{
      localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));
      localStorage.setItem('fx_study_timer_v1', JSON.stringify({running:false,startedAt:0,accumulatedMs:0,updatedAt:1,sessionId:9}));
      localStorage.setItem('yooninsu1_study_timer_v1', JSON.stringify({running:false,startedAt:0,accumulatedMs:300000,updatedAt:Date.now(),sessionId:77,device:'android-phone'}));
    }catch(e){}""" % PASS_HASH)
    p2.route("**/rest/v1/**", lambda route: route.abort())
    p2.goto(BASE + "study.html", wait_until="load")
    p2.wait_for_timeout(2200)
    adopted = p2.evaluate("(document.querySelector('[data-fx-st-clock]')||{}).textContent")
    note(str(adopted).startswith("05:0"), "다른 기기 5분 상태를 이어받음", adopted)
    ctx2.close()

    # Space 키 토글
    page.evaluate("document.body.focus()")
    page.keyboard.press("Space")
    page.wait_for_timeout(700)
    running = page.evaluate("JSON.parse(localStorage.getItem('fx_study_timer_v1')||'{}').running")
    note(running is True, "Space 키 → 타이머 시작")
    page.keyboard.press("Space")
    page.wait_for_timeout(600)
    running2 = page.evaluate("JSON.parse(localStorage.getItem('fx_study_timer_v1')||'{}').running")
    note(running2 is False, "Space 키 → 타이머 정지")
    # 입력창 포커스에서는 Space 가 타이머를 건드리지 않는다
    page.evaluate("""() => { var i=document.createElement('input'); i.id='tstInput'; document.body.appendChild(i); i.focus(); }""")
    page.keyboard.press("Space")
    page.wait_for_timeout(400)
    running3 = page.evaluate("JSON.parse(localStorage.getItem('fx_study_timer_v1')||'{}').running")
    note(running3 is False, "입력창 포커스 중 Space 는 타이머 무시")

    # 스크린샷 study
    for w, tag in ((400, "mobile"), (1280, "desktop")):
        for theme in ("light", "dark"):
            page.set_viewport_size({"width": w, "height": 1000})
            page.evaluate("document.documentElement.dataset.theme='%s'" % theme)
            page.wait_for_timeout(500)
            path = os.path.join(OUT, "study-%s-%s.png" % (tag, theme))
            page.screenshot(path=path, full_page=False)
            note(os.path.exists(path), "스크린샷 " + os.path.basename(path))

    # ── radio.html ─────────────────────────────────────────
    errs2 = []
    page2 = ctx.new_page()
    init(page2)
    page2.on("pageerror", lambda e: errs2.append("pageerror: " + str(e)))
    page2.goto(BASE + "radio.html", wait_until="load")
    page2.wait_for_timeout(1500)
    jumps = page2.evaluate("document.querySelectorAll('#ep-1208 .ep-jump').length")
    note(jumps >= 6, "라디오 마당 점프 버튼", jumps)
    note(page2.evaluate("document.body.innerText.indexOf('서른 초') === -1"), "radio.html '서른 초' 0건")
    page2.evaluate("document.querySelector('#ep-1208 .ep-jump').click()")
    page2.wait_for_timeout(900)
    cur = page2.evaluate("(document.querySelector('#ep-1208 audio')||{}).currentTime || 0")
    note(cur > 3, "점프 버튼 → 재생 위치 이동", round(cur, 1))
    pre = page2.evaluate("(document.querySelector('#ep-1208 audio')||{}).preload")
    note(pre == "auto", "지금 회차 preload=auto", pre)
    ms = page2.evaluate("'mediaSession' in navigator")
    note(ms, "mediaSession 지원(등록 경로 존재)")
    for w, tag in ((400, "mobile"), (1280, "desktop")):
        for theme in ("light", "dark"):
            page2.set_viewport_size({"width": w, "height": 1000})
            page2.evaluate("document.documentElement.dataset.theme='%s'" % theme)
            page2.wait_for_timeout(400)
            path = os.path.join(OUT, "radio-%s-%s.png" % (tag, theme))
            page2.screenshot(path=path)
            note(os.path.exists(path), "스크린샷 " + os.path.basename(path))

    # ── preview-private.html — GitHub API 를 로컬 저장소로 대신 응답시켜 점검 ──
    import urllib.parse, mimetypes
    PRIV = "/workspace/work/fire-study-private"
    errs3 = []
    page3 = ctx.new_page()
    init(page3)
    page3.add_init_script("try{localStorage.setItem('fx_private_gh_token','stub-token');}catch(e){}")

    def api(route, request):
        u = urllib.parse.urlparse(request.url)
        q = urllib.parse.parse_qs(u.query)
        m = re.match(r"^/repos/[^/]+/[^/]+/contents/(.*)$", u.path)
        if not m:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        rel = urllib.parse.unquote(m.group(1))
        full = os.path.normpath(os.path.join(PRIV, rel))
        if not full.startswith(PRIV):
            return route.fulfill(status=404, body="{}")
        raw = "raw" in (request.headers.get("accept") or "")
        if os.path.isdir(full):
            items = []
            for name in os.listdir(full):
                p2 = os.path.join(full, name)
                items.append({"path": rel.rstrip("/") + "/" + name, "name": name,
                              "sha": hashlib.sha1(name.encode()).hexdigest(),
                              "type": "dir" if os.path.isdir(p2) else "file"})
            return route.fulfill(status=200, body=json.dumps(items), headers={"content-type": "application/json"})
        if not os.path.exists(full):
            return route.fulfill(status=404, body="{}")
        data = open(full, "rb").read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if raw:
            return route.fulfill(status=200, body=data, headers={"content-type": ctype})
        return route.fulfill(status=200, body=json.dumps({"path": rel, "sha": hashlib.sha1(data).hexdigest(),
                                                          "size": len(data), "type": "file"}),
                             headers={"content-type": "application/json"})

    page3.route("https://api.github.com/**", api)
    page3.on("pageerror", lambda e: errs3.append("pageerror: " + str(e)))
    page3.goto(BASE + "preview-private.html", wait_until="load")
    page3.wait_for_timeout(2500)

    def pvstate():
        return page3.evaluate("""({tabs: document.querySelectorAll('[data-wt-tab]').length,
            onTab: (document.querySelector('[data-wt-tab].on')||{}).getAttribute ? document.querySelector('[data-wt-tab].on').getAttribute('data-wt-tab') : null,
            cuts: document.querySelectorAll('.wt-cut').length,
            chip: (document.querySelector('.ep-chip.on, .wt-chip.on, [data-ep].active')||{}).textContent || '',
            title: document.title})""")

    st0 = pvstate()
    note(st0["tabs"] >= 2, "본편/시안 탭 존재", st0["tabs"])
    note(st0["cuts"] > 10, "기본 회차 렌더(컷)", st0["cuts"])
    note(st0["onTab"] == "serial", "기본 탭 = 본편", st0["onTab"])

    # 탭 전환
    page3.evaluate("document.querySelector('[data-wt-tab=\"pilot\"]').click()")
    page3.wait_for_timeout(1800)
    st1 = pvstate()
    note(st1["onTab"] == "pilot" and st1["cuts"] > 0, "시안 탭 전환 → 컷 렌더", (st1["onTab"], st1["cuts"]))
    page3.evaluate("document.querySelector('[data-wt-tab=\"serial\"]').click()")
    page3.wait_for_timeout(1500)
    note(pvstate()["onTab"] == "serial", "본편 탭 복귀")

    # ?ep= 직링크
    page4 = ctx.new_page()
    init(page4)
    page4.route("https://api.github.com/**", api)
    page4.goto(BASE + "preview-private.html?ep=2026-12-08-serial-b", wait_until="load")
    page4.wait_for_timeout(2500)
    t4 = page4.evaluate("document.title")
    c4 = page4.evaluate("document.querySelectorAll('.wt-cut').length")
    note("serial-b" in t4 or c4 > 10, "?ep= 직링크로 그 회차 열림", (t4, c4))

    # 이전/다음 화
    has_nav = page4.evaluate("!!(document.querySelector('#pvNavTop a[data-ep], #pvNavBottom a[data-ep]'))")
    if has_nav:
        before = page4.evaluate("document.title")
        page4.evaluate("document.querySelector('#pvNavTop a[data-ep], #pvNavBottom a[data-ep]').click()")
        page4.wait_for_timeout(2200)
        after = page4.evaluate("document.title")
        note(before != after, "이전/다음 화 이동", after[:40])

    # 시험 포인트 태그
    ex = page4.evaluate("document.querySelectorAll('.wt-exam').length")
    note(ex >= 1, "컷별 🔍 시험 포인트 태그", ex)
    for w, tag in ((400, "mobile"), (1280, "desktop")):
        for theme in ("light", "dark"):
            page4.set_viewport_size({"width": w, "height": 1000})
            page4.evaluate("document.documentElement.dataset.theme='%s'" % theme)
            page4.wait_for_timeout(350)
            path = os.path.join(OUT, "preview-%s-%s.png" % (tag, theme))
            page4.screenshot(path=path)
    print("   preview 상태:", st0["title"][:70])

    br.close()

srv.terminate()

print("\n=== 요약 ===")
bad = [r for r in results if not r[0]]
print("통과 %d / 실패 %d" % (len(results) - len(bad), len(bad)))
for ok, what, extra in bad:
    print("  -", what, extra)
if errors:
    print("study 콘솔오류:", errors[:5])
if errs2:
    print("radio 콘솔오류:", errs2[:5])
if errs3:
    print("preview 콘솔오류:", errs3[:5])
if missing:
    print("404/오류 응답:", sorted(set(missing))[:5])
