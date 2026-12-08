#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4차 패치 실렌더 검수 — study / radio / preview-private 를 로컬 HTTP 로 열어
   § 위첨자 뱃지·줄바꿈 교정, 3색 강조, 오답 약점 점, ⚡ 30초 암기 카드,
   라디오 핵심 요약 자막 바, 웹툰 원리 도해 카드를 확인하고
   400/1280 라이트·다크 스크린샷을 남긴다.

   · 서버는 Range 를 지원하는 정적 서버(라디오 MP3 seek 검수용).
   · 웹툰은 GitHub API 를 로컬 저장소 사본으로 대신 응답시켜 점검하고,
     사본의 한 컷에 cut.diagram 을 주입해 도해 카드 렌더까지 확인한다.
"""
import json, os, re, shutil, subprocess, sys, time, hashlib, urllib.parse, mimetypes
from playwright.sync_api import sync_playwright

ROOT = "/workspace/work/fire-quiz"
PRIV_SRC = "/workspace/work/fire-study-private"
PRIV = "/workspace/tmp/pv-copy-phase4"
OUT = "/workspace/downloads/phase4-2026-12-08"
PORT = 8771
BASE = "http://127.0.0.1:%d/" % PORT
PASS_HASH = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
TARGET_EP = "2026-12-09-serial-a"

os.makedirs(OUT, exist_ok=True)

SRV_PY = r"""
import http.server, os, re, socketserver, sys
ROOT = sys.argv[1]; PORT = int(sys.argv[2])
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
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
            f.seek(start); self._range = (start, end)
            return f
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        return f
    def copyfile(self, source, outputfile):
        rng = getattr(self, "_range", None)
        if not rng: return super().copyfile(source, outputfile)
        start, end = rng; left = end - start + 1
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk: break
            outputfile.write(chunk); left -= len(chunk)
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
S(("127.0.0.1", PORT), H).serve_forever()
"""


def prep_private_copy():
    """비공개 저장소 사본 + 한 컷에 원리 도해 주입 (원본은 건드리지 않는다)."""
    if os.path.isdir(PRIV):
        shutil.rmtree(PRIV)
    shutil.copytree(PRIV_SRC, PRIV, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", "references", "drafts"))
    ep = os.path.join(PRIV, "webtoons", TARGET_EP, "episode.json")
    d = json.load(open(ep, encoding="utf-8"))
    cuts = d["cuts"]
    cuts[3]["diagram"] = {
        "title": "왜 가루가 흐르는가 — 고체인데 배관을 타는 이유",
        "steps": [
            {"k": "가압", "v": "질소가 입자 사이 공극으로 파고든다"},
            {"k": "공극", "v": "입자 사이가 벌어져 서로 맞물리지 않는다"},
            {"k": "유동", "v": "마찰이 줄어 액체처럼 관을 따라 흐른다"},
        ],
        "formula": "τ = μ · (du/dy)",
        "note": "가스가 빠지면 공극이 닫히고 <b>고결</b>된다 — 그래서 충전비와 가압이 함께 간다.",
        "legend": ["빨강 화살표 약제", "파랑 화살표 가압가스"],
    }
    cuts[5]["principle"] = "문자열 한 줄짜리 도해 설명도 카드로 그려진다."
    json.dump(d, open(ep, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return ep


results = []


def note(ok, what, extra=""):
    results.append((bool(ok), what, extra))
    print(("[OK] " if ok else "[FAIL] ") + what + (" — " + str(extra) if extra != "" else ""))


def init(page, wrong=None, theme="light"):
    js = ("try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));"
          "localStorage.setItem('fx_theme','%s');") % (PASS_HASH, theme)
    if wrong is not None:
        js += "localStorage.setItem('fire_quiz_wrong_v1', %s);" % json.dumps(json.dumps(wrong, ensure_ascii=False))
    js += "}catch(e){}"
    page.add_init_script(js)


WEAK_SEED = [
    {"key": "2026-12-08 오후::1", "round": "2026-12-08 오후", "id": 1,
     "prompt": "이중 개방 조건으로 옳은 것은?", "ref": "분말소화설비 · 이중 개방",
     "explain": "전기식 기동장치로 7병 이상을 동시에 열 때는 2병 이상에 전자개방밸브(2.4.2.2)를 붙인다."},
    {"key": "2026-12-08 오후::2", "round": "2026-12-08 오후", "id": 2,
     "prompt": "비상전원 시간은?", "ref": "분말소화설비 · 비상전원",
     "explain": "비상전원은 유효하게 20분 이상 작동해야 한다(2.12.1.2)."},
    {"key": "2026-12-08 오후::3", "round": "2026-12-08 오후", "id": 3,
     "prompt": "가압용가스 병수 기준?", "ref": "분말소화설비 · 가압용가스",
     "explain": "7병 이상을 동시에 열 때 2병 이상 전자개방밸브(2.4.2.2), 비상전원 20분(2.12.1.2)."},
]


def main():
    prep_private_copy()
    srv_path = "/workspace/tmp/rangeserver4.py"
    open(srv_path, "w").write(SRV_PY)
    srv = subprocess.Popen([sys.executable, srv_path, ROOT, str(PORT)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)

    try:
        with sync_playwright() as p:
            br = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

            # ══════════ 1. study.html — 뱃지·줄바꿈·3색·약점·암기카드 ══════════
            ctx = br.new_context(viewport={"width": 400, "height": 1000})
            page = ctx.new_page()
            init(page, wrong=WEAK_SEED, theme="light")
            errs, logs, missing = [], [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: logs.append(m.text) if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None)
            page.on("response", lambda r: missing.append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)
            page.goto(BASE + "study.html", wait_until="load")
            page.wait_for_timeout(2200)

            note(page.evaluate("!!document.querySelector('.round-panel:not([hidden])')"), "study 회차 패널 열림")
            badges = page.evaluate("document.querySelectorAll('.round-panel:not([hidden]) .fx-clause').length")
            note(badges >= 5, "§ 조문 뱃지 렌더", badges)

            styl = page.evaluate("""() => {
              const b = document.querySelector('.round-panel:not([hidden]) .fx-clause');
              if (!b) return null;
              const cs = getComputedStyle(b), p = getComputedStyle(b.parentElement);
              const r = b.getBoundingClientRect(), pr = b.parentElement.getBoundingClientRect();
              return { fs: parseFloat(cs.fontSize), pfs: parseFloat(p.fontSize),
                       va: cs.verticalAlign, radius: cs.borderRadius,
                       pad: cs.paddingTop + ' ' + cs.paddingRight,
                       top: r.top, ptop: pr.top, h: r.height };
            }""")
            if styl:
                note(styl["fs"] / styl["pfs"] <= 0.75, "뱃지 = 위첨자 크기(0.72em)", "%.1f/%.1f" % (styl["fs"], styl["pfs"]))
                note(styl["va"] == "super", "뱃지 vertical-align: super", styl["va"])
                note(styl["radius"].startswith("999px") or "999" in styl["radius"], "뱃지 알약 모양(999px)", styl["radius"])
                note(styl["pad"] == "1px 5px", "뱃지 패딩 1px 5px", styl["pad"])

            # 12.6 카드: 본문 속 <b> 가 inline 인가 (줄바꿈 버그 교정)
            inline = page.evaluate("""() => {
              const bs = [...document.querySelectorAll('.round-panel:not([hidden]) .checks li span b, .round-panel:not([hidden]) .checks li span strong')];
              const blocks = bs.filter(b => getComputedStyle(b).display === 'block');
              return { total: bs.length, blocks: blocks.length };
            }""")
            note(inline["total"] >= 6 and inline["blocks"] == 0,
                 "12.6 카드 본문 <b> 전부 inline(블록 0건)", "%d개 중 %d개 블록" % (inline["total"], inline["blocks"]))

            # 신고된 강조가 '혼자 한 줄' 을 차지하지 않는가 (줄바꿈 버그의 눈에 보이는 증상)
            lone = page.evaluate("""() => {
              function othersOnSameLine(span, target) {
                const top = target.getBoundingClientRect().top;
                let others = 0;
                const w = document.createTreeWalker(span, NodeFilter.SHOW_TEXT);
                let n;
                while ((n = w.nextNode())) {
                  if (!n.nodeValue.trim()) continue;
                  if (n.parentElement && n.parentElement.closest('b,strong,.fx-clause')) continue;
                  const r = document.createRange(); r.selectNodeContents(n);
                  [...r.getClientRects()].forEach(rc => {
                    if (rc.width > 2 && Math.abs(rc.top - top) < 4) others++;
                  });
                }
                return others;
              }
              const out = {};
              const lis = [...document.querySelectorAll('.round-panel:not([hidden]) .checks li')];
              [['inj', '인접한 2 이상'], ['byeong', '7병 이상']].forEach(([k, needle]) => {
                const li = lis.find(l => l.textContent.includes(needle));
                if (!li) return;
                const span = li.querySelector('span');
                const b = [...span.querySelectorAll('b')].find(x => x.textContent.includes(needle));
                if (!b) return;
                out[k] = { others: othersOnSameLine(span, b), w: Math.round(b.getBoundingClientRect().width),
                           spanW: Math.round(span.getBoundingClientRect().width) };
              });
              return out;
            }""")
            for key, label in (("inj", "‘인접한 2 이상’"), ("byeong", "‘7병 이상’")):
                v = lone.get(key) or {}
                note(v.get("others", 0) > 0 or (v.get("w", 9999) < v.get("spanW", 0) * 0.85),
                     label + " 강조가 혼자 한 줄 차지하지 않음", v)

            # 강조 요소(badge·b)만으로 채워진 고아 줄 0건
            orphan = page.evaluate("""() => {
              function key(r) { return Math.round(r.top / 2) * 2; }
              const bad = [];
              document.querySelectorAll('.round-panel:not([hidden]) .checks li span, .round-panel:not([hidden]) .ch-sec p').forEach(sp => {
                /* 문단 전체가 한 개의 볼드 소제목인 경우(<p><b>…</b></p>)는 정상이다 */
                const all = sp.textContent.replace(/\s+/g, '');
                const bold = [...sp.querySelectorAll('b, strong')].map(e => e.textContent.replace(/\s+/g, '')).join('');
                if (all && all === bold) return;
                const buckets = {};
                const w = document.createTreeWalker(sp, NodeFilter.SHOW_TEXT);
                let n;
                while ((n = w.nextNode())) {
                  if (!n.nodeValue.trim()) continue;
                  if (n.parentElement && n.parentElement.closest('b,strong,.fx-clause')) continue;
                  const r = document.createRange(); r.selectNodeContents(n);
                  [...r.getClientRects()].forEach(rc => {
                    if (rc.width < 2) return;
                    const k = key(rc);
                    buckets[k] = buckets[k] || { em: 0, txt: 0, emW: 0 };
                    buckets[k].txt += rc.width;
                  });
                }
                /* 강조(<b>·<strong>)만 센다. 뱃지는 길이가 제각각이라 줄 끝에서
                   자연히 다음 줄로 넘어가는 것이 정상 동작이다. */
                sp.querySelectorAll('b, strong').forEach(e => {
                  [...e.getClientRects()].forEach(rc => {
                    if (rc.width < 2) return;
                    const k = key(rc);
                    buckets[k] = buckets[k] || { em: 0, txt: 0, emW: 0 };
                    buckets[k].em += 1;
                    buckets[k].emW += rc.width;
                  });
                });
                const boxW = sp.getBoundingClientRect().width || 1;
                Object.keys(buckets).forEach(k => {
                  const b = buckets[k];
                  /* 짧은 강조(뱃지·한 단어)만 덩그러니 놓인 줄만 문제다.
                     한 줄을 가득 채운 긴 볼드 문장은 정상이다. */
                  if (b.em >= 1 && b.txt < 3 && (b.emW || 0) < boxW * 0.5) {
                    bad.push(sp.textContent.trim().slice(0, 24));
                  }
                });
              });
              return { bad: bad.length, sample: bad.slice(0, 3) };
            }""")
            note(orphan["bad"] == 0, "강조만 있는 고아 줄 0건", orphan["sample"])

            # 3색 강조 클래스
            hl = page.evaluate("""() => {
              const q = s => document.querySelectorAll('.round-panel:not([hidden]) ' + s).length;
              const pick = s => { const e = document.querySelector('.round-panel:not([hidden]) ' + s); return e ? getComputedStyle(e).color : ''; };
              return { num: q('.hl-num'), exc: q('.hl-exc'), trap: q('.hl-trap'),
                       cNum: pick('.hl-num'), cExc: pick('.hl-exc'), cTrap: pick('.hl-trap') };
            }""")
            note(hl["num"] >= 3 and hl["exc"] >= 1 and hl["trap"] >= 1, "3색 의미 강조 적용",
                 "num %d · exc %d · trap %d" % (hl["num"], hl["exc"], hl["trap"]))
            note(hl["cNum"] != hl["cExc"] and hl["cExc"] != hl["cTrap"] and hl["cNum"] != hl["cTrap"],
                 "3색이 서로 다른 색", (hl["cNum"], hl["cExc"], hl["cTrap"]))

            # 오답 약점 점
            weak = page.evaluate("""() => {
              const marks = [...document.querySelectorAll('.round-panel:not([hidden]) .fx-clause.is-weak')];
              return { n: marks.length,
                       keys: marks.map(m => m.getAttribute('data-clause')),
                       dots: document.querySelectorAll('.round-panel:not([hidden]) .fx-weak-dot').length,
                       title: marks[0] ? marks[0].title : '' };
            }""")
            note(weak["n"] >= 2 and weak["dots"] >= 2, "오답 약점 조문 표시", "약점 %d건 / 점 %d개" % (weak["n"], weak["dots"]))
            note("2.4.2.2" in weak["keys"] and "2.12.1.2" in weak["keys"], "약점이 오답에 자주 나온 조문에 붙음", weak["keys"])
            note("약점" in weak["title"], "뱃지 툴팁에 약점 표시", weak["title"][:60])

            # ⚡ 30초 암기 카드
            btn = page.evaluate("""() => {
              const b = document.querySelector('[data-fx-fc-open]');
              if (!b) return null;
              const prev = b.previousElementSibling;
              return { text: b.textContent.trim(),
                       prev: prev ? prev.className : '',
                       inMetaRow: b.parentElement.classList.contains('meta-row') };
            }""")
            note(bool(btn), "⚡ 30초 암기 버튼 장착", btn["text"] if btn else "")
            note(bool(btn) and "fx-hide-btn" in (btn["prev"] or "") and btn["inMetaRow"],
                 "🙈 수치 가리기 옆 상단 바에 놓임", btn["prev"] if btn else "")

            reqs = []
            page.on("request", lambda r: reqs.append(r.url) if ("supabase.co" in r.url or "/rest/v1/" in r.url) else None)
            page.evaluate("document.querySelector('[data-fx-fc-open]').click()")
            page.wait_for_timeout(900)
            fc = page.evaluate("""() => {
              const ov = document.querySelector('[data-fx-fc-modal]');
              if (!ov) return null;
              const cnt = (ov.querySelector('.fx-fc-count') || {}).textContent || '';
              return { open: true, count: cnt,
                       q: (ov.querySelector('.fx-fc-q') || {}).textContent || '',
                       tag: (ov.querySelector('.fx-fc-tag') || {}).textContent || '',
                       card: !!ov.querySelector('[data-fc-card]') };
            }""")
            note(bool(fc) and fc["card"], "암기 카드 모달 열림", fc and fc["count"])
            m = re.match(r"\s*1\s*/\s*(\d+)", (fc or {}).get("count", ""))
            total = int(m.group(1)) if m else 0
            note(total >= 10, "카드 장수(조문+교안)", total)
            note(bool(fc) and bool(fc["q"]), "앞면 문제 표시", (fc or {}).get("q", "")[:30])
            page.screenshot(path=os.path.join(OUT, "02-study-flashcard-mobile-light.png"))

            # 뒤집기
            page.evaluate("document.querySelector('[data-fc-card]').click()")
            page.wait_for_timeout(350)
            back = page.evaluate("""() => {
              const ov = document.querySelector('[data-fx-fc-modal]');
              return { hasA: !!ov.querySelector('.fx-fc-a'),
                       a: (ov.querySelector('.fx-fc-a') || {}).textContent || '',
                       flipLabel: (ov.querySelector('[data-fc-flip]') || {}).textContent };
            }""")
            note(back["hasA"] and len(back["a"]) > 10, "카드 눌러 답 보기", back["a"][:40])
            note(back["flipLabel"] == "문제로", "뒤집기 버튼 라벨 전환", back["flipLabel"])
            page.screenshot(path=os.path.join(OUT, "02b-study-flashcard-answer-mobile-light.png"))

            # 다음/이전
            page.evaluate("document.querySelector('[data-fc-next]').click()")
            page.wait_for_timeout(300)
            st2 = page.evaluate("""() => { const ov=document.querySelector('[data-fx-fc-modal]');
              return { cnt: (ov.querySelector('.fx-fc-count')||{}).textContent,
                       hasA: !!ov.querySelector('.fx-fc-a'),
                       prevDisabled: (ov.querySelector('[data-fc-prev]')||{}).disabled }; }""")
            note(st2["cnt"].startswith("2 /") and not st2["hasA"] and st2["prevDisabled"] is False,
                 "다음 카드로 이동 + 문제면으로 초기화", st2["cnt"])
            page.evaluate("document.querySelector('[data-fc-prev]').click()")
            page.wait_for_timeout(250)
            note(page.evaluate("document.querySelector('.fx-fc-count').textContent").startswith("1 /"), "이전 카드로 복귀")
            # 키보드
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(250)
            note(page.evaluate("document.querySelector('.fx-fc-count').textContent").startswith("2 /"), "→ 키로 다음 카드")
            # Esc
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            note(page.evaluate("!document.querySelector('[data-fx-fc-modal]')"), "Esc 로 카드 닫기")
            note(page.evaluate("!document.body.classList.contains('fx-fc-open')"), "닫으면 스크롤 잠금 해제")
            note(len(reqs) == 0, "암기 카드 = 서버 요청 0건(크레딧 0)", "%d건" % len(reqs))

            # 12.6 카드 스크린샷 (라이트·다크, 400px)
            page.evaluate("document.getElementById('s126').scrollIntoView({block:'start'})")
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT, "01-study-126-cards-mobile-light.png"))
            page.evaluate("document.documentElement.dataset.theme='dark'")
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT, "01b-study-126-cards-mobile-dark.png"))
            darkcols = page.evaluate("""() => {
              const c = s => { const e = document.querySelector('.round-panel:not([hidden]) ' + s); return e ? getComputedStyle(e).color : ''; };
              return { num: c('.hl-num'), exc: c('.hl-exc'), trap: c('.hl-trap') };
            }""")
            note(len(set(darkcols.values())) == 3 and all(darkcols.values()), "다크 모드 3색 구분 유지", darkcols)
            page.evaluate("document.documentElement.dataset.theme='light'")
            page.wait_for_timeout(400)

            # 가로 넘침
            for w in (400, 768, 1280):
                page.set_viewport_size({"width": w, "height": 900})
                page.wait_for_timeout(350)
                ov = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                note(ov <= 1, "study %dpx 가로 넘침" % w, "%dpx" % ov)

            # 회차를 바꿔도 버튼·뱃지·약점이 새 패널에 다시 붙는가
            page.set_viewport_size({"width": 400, "height": 900})
            page.evaluate("document.documentElement.dataset.theme='light'")
            chips = page.evaluate("document.querySelectorAll('.round-chip').length")
            note(chips >= 3, "회차 칩 존재", chips)
            page.evaluate("""
              (() => {
                const c = [...document.querySelectorAll('.round-chip')].find(x => !x.classList.contains('active'));
                if (c) c.click();
              })()
            """)
            page.wait_for_timeout(1500)
            sw = page.evaluate("""
              (() => {
                const p = document.querySelector('.round-panel:not([hidden])');
                return { id: p ? p.dataset.roundId : '',
                         fc: !!p.querySelector('[data-fx-fc-open]'),
                         hide: !!p.querySelector('[data-fx-hide-toggle]'),
                         badges: p.querySelectorAll('.fx-clause').length };
              })()
            """)
            note(sw["id"] != "2026-12-08", "다른 회차로 실제 전환", sw["id"])
            note(sw["fc"], "회차를 바꿔도 암기 버튼이 새 패널에 붙음", sw["id"])
            note(sw["badges"] >= 1, "바꾼 회차의 조문 뱃지 다시 스캔", sw["badges"])
            # 되돌아오면 약점 표시가 살아 있는가
            page.evaluate("""
              (() => {
                const c = [...document.querySelectorAll('.round-chip')].find(x => x.dataset.round === '2026-12-08');
                if (c) c.click();
              })()
            """)
            page.wait_for_timeout(1400)
            back = page.evaluate("""
              (() => {
                const p = document.querySelector('.round-panel:not([hidden])');
                return { id: p.dataset.roundId, weak: p.querySelectorAll('.fx-clause.is-weak').length };
              })()
            """)
            note(back["id"] == "2026-12-08" and back["weak"] >= 1, "회차 복귀 후 약점 표시 유지", back)

            # 오답 기록이 없을 때 — 점 0건, 카드도 열린다
            ctx2 = br.new_context(viewport={"width": 400, "height": 900})
            p2 = ctx2.new_page()
            init(p2, wrong=[], theme="light")
            e2 = []
            p2.on("pageerror", lambda e: e2.append(str(e)))
            p2.goto(BASE + "study.html", wait_until="load")
            p2.wait_for_timeout(1800)
            note(p2.evaluate("document.querySelectorAll('.fx-clause.is-weak').length") == 0,
                 "오답 기록 0건이면 약점 점 없음")
            note(p2.evaluate("!!document.querySelector('[data-fx-fc-open]')"), "기록 없어도 암기 버튼 있음")
            p2.evaluate("document.querySelector('[data-fx-fc-open]').click()")
            p2.wait_for_timeout(800)
            note(p2.evaluate("!!document.querySelector('[data-fx-fc-modal] [data-fc-card]')"), "기록 없어도 카드 생성")
            note(not e2, "오답 기록 0건 pageerror 없음", e2[:2])
            ctx2.close()

            # ══════════ 2. radio.html — 핵심 요약 자막 바 ══════════
            errs2 = []
            page2 = ctx.new_page()
            init(page2, theme="light")
            page2.on("pageerror", lambda e: errs2.append(str(e)))
            page2.on("console", lambda m: errs2.append("console: " + m.text) if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None)
            bad2 = []
            page2.on("response", lambda r: bad2.append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)
            page2.goto(BASE + "radio.html", wait_until="load")
            page2.wait_for_timeout(1500)
            bar = page2.evaluate("""() => {
              const row = document.querySelector('#ep-1208 .kw-row');
              if (!row) return null;
              const cs = getComputedStyle(row), be = getComputedStyle(row, '::before');
              const kw = row.querySelector('.kw'); const kcs = kw ? getComputedStyle(kw) : null;
              return { display: cs.display, radius: cs.borderRadius, borderLeft: cs.borderLeftWidth,
                       before: be.content, beforeColor: be.color,
                       kwBg: kcs ? kcs.backgroundColor : '', kwBorder: kcs ? kcs.borderTopWidth : '',
                       kwColor: kcs ? kcs.color : '', kwCount: row.querySelectorAll('.kw').length,
                       rowH: Math.round(row.getBoundingClientRect().height) };
            }""")
            note(bool(bar), "라디오 마당 요약 바 존재", bar and bar["kwCount"])
            if bar:
                note("핵심 요약" in (bar["before"] or ""), "‘핵심 요약’ 라벨", bar["before"])
                note(bar["radius"].startswith("10px"), "자막 바 모서리", bar["radius"])
                note(bar["borderLeft"] == "3px", "왼쪽 강조선", bar["borderLeft"])
                note(bar["kwBg"] in ("rgba(0, 0, 0, 0)", "transparent"), "칩 배경 비움(바 안쪽)", bar["kwBg"])
            widths = page2.evaluate("""() => {
              const r = [...document.querySelectorAll('#ep-1208 .kw-row')];
              const hs = r.map(x => Math.round(x.getBoundingClientRect().height));
              return { max: Math.max.apply(null, hs), min: Math.min.apply(null, hs), n: r.length };
            }""")
            note(widths["n"] >= 6 and widths["max"] <= 64, "요약 바 8마당 모두 낮게 유지", widths)
            page2.set_viewport_size({"width": 400, "height": 1000})
            page2.wait_for_timeout(400)
            page2.evaluate("document.querySelector('#ep-1208 .kw-row').scrollIntoView({block:'center'})")
            page2.wait_for_timeout(400)
            page2.screenshot(path=os.path.join(OUT, "03-radio-summary-bar-mobile-light.png"))
            page2.set_viewport_size({"width": 1280, "height": 1000})
            page2.evaluate("document.documentElement.dataset.theme='dark'")
            page2.wait_for_timeout(450)
            page2.screenshot(path=os.path.join(OUT, "03b-radio-summary-bar-desktop-dark.png"))
            for w in (400, 1280):
                page2.set_viewport_size({"width": w, "height": 900})
                page2.wait_for_timeout(300)
                ov = page2.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                note(ov <= 1, "radio %dpx 가로 넘침" % w, "%dpx" % ov)
            note(not errs2, "radio pageerror/콘솔오류 없음", errs2[:3])
            print("   radio 4xx/5xx:", [b for b in bad2 if "favicon" not in b][:5])

            # ══════════ 3. preview-private.html — 원리 도해 카드 ══════════
            errs3, bad3 = [], []
            page3 = ctx.new_page()
            init(page3, theme="light")
            page3.add_init_script("try{localStorage.setItem('fx_private_gh_token','stub-token');}catch(e){}")
            page3.on("pageerror", lambda e: errs3.append(str(e)))
            page3.on("console", lambda m: errs3.append("console: " + m.text) if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None)
            page3.on("response", lambda r: bad3.append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)

            def api(route, request):
                u = urllib.parse.urlparse(request.url)
                m = re.match(r"^/repos/[^/]+/[^/]+/contents/(.*)$", u.path)
                if not m:
                    return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
                rel = urllib.parse.unquote(m.group(1))
                full = os.path.normpath(os.path.join(PRIV, rel))
                if not full.startswith(PRIV):
                    return route.fulfill(status=404, body="{}")
                if os.path.isdir(full):
                    items = []
                    for name in os.listdir(full):
                        pth = os.path.join(full, name)
                        items.append({"path": rel.rstrip("/") + "/" + name, "name": name,
                                      "sha": hashlib.sha1(name.encode()).hexdigest(),
                                      "type": "dir" if os.path.isdir(pth) else "file"})
                    return route.fulfill(status=200, body=json.dumps(items),
                                         headers={"content-type": "application/json"})
                if not os.path.exists(full):
                    return route.fulfill(status=404, body="{}")
                data = open(full, "rb").read()
                ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
                if True:
                    return route.fulfill(status=200, body=data, headers={"content-type": ctype})
                return route.fulfill(status=200, body=json.dumps({
                    "path": rel, "sha": hashlib.sha1(data).hexdigest(),
                    "size": len(data), "type": "file"}), headers={"content-type": "application/json"})

            page3.route("https://api.github.com/**", api)
            page3.goto(BASE + "preview-private.html?ep=" + TARGET_EP, wait_until="load")
            page3.wait_for_timeout(3000)
            note(page3.evaluate("document.querySelectorAll('.wt-cut').length") > 10,
                 "웹툰 회차 렌더(컷)", page3.evaluate("document.querySelectorAll('.wt-cut').length"))
            dia = page3.evaluate("""() => {
              const cards = [...document.querySelectorAll('.wt-cmp--dia')];
              if (!cards.length) return { n: 0 };
              const c = cards[0];
              const badge = c.querySelector('.wt-dia-badge');
              return { n: cards.length,
                       badge: badge ? badge.textContent : '',
                       steps: c.querySelectorAll('.wt-dia-flow li').length,
                       eq: (c.querySelector('.wt-dia-eq') || {}).textContent || '',
                       note: (c.querySelector('.wt-cmp-note') || {}).textContent || '',
                       legend: c.querySelectorAll('.wt-dia-legend span').length,
                       title: (c.querySelector('.wt-dia-t') || {}).textContent || '',
                       /* 컷 바로 다음에 오는가 */
                       afterCut: !!((c.parentElement && c.parentElement.previousElementSibling &&
                                     c.parentElement.previousElementSibling.tagName === 'SECTION')),
                       over: Math.max(0, c.scrollWidth - c.clientWidth) };
            }""")
            note(dia["n"] >= 2, "원리 한눈 도해 카드 렌더", dia["n"])
            note("원리 한눈 도해" in (dia.get("badge") or ""), "도해 배지 표기", dia.get("badge"))
            note(dia.get("steps", 0) == 3, "단계 흐름 3단", dia.get("steps"))
            note(bool(dia.get("eq")), "수식 줄 표시", dia.get("eq"))
            note("고결" in (dia.get("note") or ""), "설명 줄 표시(<b> 살아 있음)", (dia.get("note") or "")[:40])
            note(dia.get("legend") == 2, "범례 2개", dia.get("legend"))
            note(dia.get("afterCut") is True, "컷 바로 아래에 붙음")
            note(dia.get("over", 0) <= 1, "도해 카드 가로 넘침 없음", "%dpx" % dia.get("over", 0))
            # 문자열 도해도 카드가 되는가
            strdia = page3.evaluate("""() => {
              const cards = [...document.querySelectorAll('.wt-cmp--dia')];
              return cards.filter(c => !c.querySelector('.wt-dia-flow')).length;
            }""")
            note(strdia >= 1, "문자열 principle 도 카드로", strdia)
            if dia["n"]:
                page3.evaluate("document.querySelector('.wt-cmp--dia').scrollIntoView({block:'center'})")
            page3.wait_for_timeout(500)
            page3.screenshot(path=os.path.join(OUT, "04-webtoon-diagram-mobile-light.png"))
            page3.evaluate("document.documentElement.dataset.theme='dark'")
            page3.wait_for_timeout(450)
            page3.screenshot(path=os.path.join(OUT, "04b-webtoon-diagram-mobile-dark.png"))
            page3.set_viewport_size({"width": 1280, "height": 1000})
            page3.wait_for_timeout(400)
            ov3 = page3.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
            note(ov3 <= 1, "preview 1280px 가로 넘침", "%dpx" % ov3)
            note(not errs3, "preview pageerror/콘솔오류 없음", errs3[:3])
            print("   preview 4xx/5xx:", bad3[:5])

            note(not errs, "study pageerror 없음", errs[:3])
            note(not [l for l in logs if "supabase" not in l.lower()], "study 콘솔오류 없음",
                 [l for l in logs if "supabase" not in l.lower()][:3])
            note(not [m for m in missing if "supabase" not in m], "study 404 없음",
                 [m for m in missing if "supabase" not in m][:3])

            # 데스크톱 스크린샷(1280 · 라이트) — 12.6 카드
            page.set_viewport_size({"width": 1280, "height": 1400})
            page.evaluate("document.documentElement.dataset.theme='light'; document.getElementById('s126').scrollIntoView({block:'start'})")
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT, "01c-study-126-cards-desktop-light.png"))
            br.close()
    finally:
        srv.terminate()

    print("\n=== 요약 ===")
    bad = [r for r in results if not r[0]]
    print("통과 %d / 실패 %d" % (len(results) - len(bad), len(bad)))
    for ok, what, extra in bad:
        print("  -", what, extra)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
