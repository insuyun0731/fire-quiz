#!/usr/bin/env python3
"""5차 대개편(2026-12-09~10) 자동 검증 — 실제 브라우저에서 화면·동작을 확인한다.

    LD_LIBRARY_PATH=... python3 tools/verify_phase5.py

2026-12-10 개편: 검사를 **열린 회차 하나**로 한정하고, 시뮬레이터는 화면(DOM)에서
찾아 누른다. 회차가 바뀌어도 이 스크립트에 id 를 더하지 않아도 된다.

검사 항목
  홈     5단계 루틴·이어하기·동기화 칩·같은 날짜 교차 이동
  교안   숫자 짝 카드(8쌍 + 더 보기·중복 제거) · 3줄 골격 · 계산 3·4탭 · 미니 목차
         검색 · 약점/개정 필터 · 약점 회차 점프 · 시뮬 프리셋(데이터) · 표 안내 1줄
         12-09 검수표 마운트
  라디오 배속·±15초·마디 반복·수면 타이머·북마크 · 미니표(7행)·구술 인출(3문항)
         검수표 마운트 중복 id 제거
  서술형 감점 포인트 3선 · timePlan 7구간 페이스메이커 · 검색 · 폐지 기준 병기
  웹툰   normDiagram/normCompare 의 문자열 JSON 파싱(원문 노출 차단)
  공통   FX5 도구 · AI 해설 모음 '완료 건만 보기' · ⏱️ 공부시간 오프라인 안내
"""
import json
import os
import re
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791

PASS = []
FAIL = []

# 2026-12-10 회차 — 오늘의 열린 회차(시뮬레이터 hy1·hy2·hy3)
OPEN_ROUND = "2026-12-10"


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append(name + ((" — " + detail) if detail and not cond else ""))
    print(("  ✅ " if cond else "  ❌ ") + name + (("  [" + detail + "]") if detail and not cond else ""))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return httpd


def panel(pg, rnd=OPEN_ROUND):
    """열린(또는 지정한) 회차 패널 로케이터 — 회차 한정 검사의 기본 단위."""
    return pg.locator(f'.round-panel[data-round-id="{rnd}"]')


def text_of(pg, sel):
    try:
        return pg.locator(sel).first.inner_text().strip()
    except Exception:  # noqa: BLE001
        return ""


def main():
    from playwright.sync_api import sync_playwright

    httpd = serve()
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        def page_for(path, width=400, wait=1600):
            ctx = browser.new_context(viewport={"width": width, "height": 900})
            ctx.add_init_script(
                "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));}catch(e){}"
            )
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(path + ": " + str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/{path}", wait_until="load", timeout=45000)
            pg.wait_for_timeout(wait)
            return ctx, pg

        # ── 홈 ─────────────────────────────────────────────
        print("\n[홈]")
        ctx, pg = page_for("home.html")
        ok("5단계 루틴 5칸", pg.locator("#hmRoutineBar > li").count() == 5,
           str(pg.locator("#hmRoutineBar > li").count()))
        ok("이어하기 버튼 문구", bool(pg.locator("#hmContinue").inner_text().strip()))
        ok("서버 동기화 칩", pg.locator("#hm5Sync span").count() == 1)
        ok("같은 날짜 교차 이동 6칸", pg.locator("#hmCrossRow a").count() >= 6,
           str(pg.locator("#hmCrossRow a").count()))
        # ⏱️ 공부시간 — 오프라인이면 가지 않고 안내를 띄운다
        ctx.set_offline(True)
        pg.wait_for_timeout(300)
        pg.evaluate("() => { navigator.onLine === false ? null : null; }")
        pg.locator("a.nav-badge--study").first.click(force=True)
        pg.wait_for_timeout(500)
        toast = pg.locator("#fxOffNotice")
        ok("오프라인 공부시간 안내", toast.count() == 1 and "오프라인" in toast.inner_text(),
           toast.inner_text() if toast.count() else "토스트 없음")
        ok("오프라인 공부시간 탭 표시", pg.locator("a.nav-badge--study[data-offline='1']").count() >= 1)
        ok("안내 중에는 이동하지 않음", "home.html" in pg.url or pg.url.endswith("/"), pg.url)
        ctx.set_offline(False)
        ctx.close()

        # ── 교안 ───────────────────────────────────────────
        print("\n[교안]")
        # 지연 로드 회귀 — 첫 로딩 무게(2026-12-10 경량화)
        study_src = open(os.path.join(ROOT, "study.html"), encoding="utf-8").read()
        study_kb = len(study_src.encode("utf-8")) / 1024
        ok("study.html 500 KB 미만(과거 회차는 조각으로 분리)", study_kb < 500, f"{study_kb:.0f} KB")
        lazy_n = study_src.count('data-lazy="data/study-rounds/')
        ok("과거 회차 10개가 조각으로 나뉨", lazy_n == 10, str(lazy_n))
        ok("최근 2회차는 문서 안에 그대로", '<span class="sn">13.1</span>' in study_src and '<span class="sn">14.1</span>' in study_src)
        ctx, pg = page_for("study.html", wait=2400)
        openp = panel(pg)
        ok("열린 회차 = 12-10", openp.count() == 1 and openp.is_visible(), str(openp.count()))

        # 숫자 짝 카드 — 8쌍까지 보이고 나머지는 더 보기
        ok("숫자 짝 카드 1개(열린 회차)", openp.locator(".fx5-pairs").count() == 1,
           str(openp.locator(".fx5-pairs").count()))
        shown = openp.locator('.fx5-pairs-grid[data-fx5-pairs-page="1"] .fx5-pair').count()
        total = openp.locator(".fx5-pair").count()
        ok("숫자 짝 8쌍까지 보임", 1 <= shown <= 8, str(shown))
        ok("숫자 짝 나머지는 더 보기", total > 8 and openp.locator("[data-fx5-pairs-more]").count() == 1,
           f"전체 {total} · 더보기 {openp.locator('[data-fx5-pairs-more]').count()}")
        more_txt = openp.locator("[data-fx5-pairs-more]").inner_text().strip() if total > 8 else ""
        ok("‘외 n쌍 더 보기’ 문구", "외" in more_txt and "더 보기" in more_txt, more_txt)
        if total > 8:
            seen_before = openp.locator('.fx5-pairs-grid[data-fx5-pairs-page="2"] .fx5-pair:visible').count()
            openp.locator("[data-fx5-pairs-more]").click()
            pg.wait_for_timeout(250)
            seen_after = openp.locator('.fx5-pairs-grid[data-fx5-pairs-page="2"] .fx5-pair:visible').count()
            ok("더 보기 펼침", seen_before == 0 and seen_after > 0, f"{seen_before} → {seen_after}")
            openp.locator("[data-fx5-pairs-less]").click()
            pg.wait_for_timeout(200)
            ok("접기", openp.locator('.fx5-pairs-grid[data-fx5-pairs-page="2"] .fx5-pair:visible').count() == 0)
        # 같은 짝이 두 번 나오지 않는가 (a·b 뒤집힘 포함)
        pairs_js = pg.evaluate("""() => {
          const box = document.querySelector('.round-panel:not([hidden]) .fx5-pairs');
          if (!box) return [];
          return [...box.querySelectorAll('.fx5-pair')].map(el => {
            const codes = [...el.querySelectorAll('.fx5-pair-v code')].map(c => c.textContent.trim());
            return codes.slice(0, 2).sort().join('|');
          });
        }""")
        ok("숫자 짝 중복 없음", len(pairs_js) == len(set(pairs_js)), f"{len(pairs_js)}쌍 중 중복 {len(pairs_js) - len(set(pairs_js))}")

        ok("3줄 골격 8절(열린 회차)", openp.locator(".fx5-skel").count() == 8,
           str(openp.locator(".fx5-skel").count()))
        ok("계산 카드(열린 회차)", openp.locator(".fx5-calc").count() >= 8,
           str(openp.locator(".fx5-calc").count()))
        four = openp.locator(".fx5-calc[data-fx5-calc-4]")
        ok("계산 4탭(mid 있음)", four.count() >= 1, str(four.count()))
        if four.count():
            tabs = four.first.locator(".fx5-calc-tab").all_inner_texts()
            ok("4탭 이름 = 공식·대입·중간 전개·검산",
               len(tabs) == 4 and "중간 전개" in tabs[2] and "검산" in tabs[3], " / ".join(tabs))
            four.first.locator(".fx5-calc-tab").nth(2).click()
            pg.wait_for_timeout(200)
            body = four.first.locator(".fx5-calc-step.on").inner_text()
            ok("중간 전개 본문 열림", len(body.strip()) > 5, body[:40])
        # calc.mid 보강 결과 — 12-09(예전 3탭)까지 전 항목이 4탭이어야 한다
        grade4 = pg.evaluate("""() => {
          const out = {};
          ['2026-12-10', '2026-12-09'].forEach(rid => {
            const p = document.querySelector('.round-panel[data-round-id="' + rid + '"]');
            if (!p) return;
            out[rid] = [p.querySelectorAll('.fx5-calc[data-fx5-calc-4]').length, p.querySelectorAll('.fx5-calc').length];
          });
          return out;
        }""")
        grade4_ok = bool(grade4) and all(v[0] == v[1] and v[1] >= 3 for v in grade4.values())
        grade4_tabs = pg.evaluate("""() => {
          const out = {};
          document.querySelectorAll('.round-panel[data-round-id="2026-12-09"] .fx5-calc').forEach((c, i) => {
            out[i] = [...c.querySelectorAll('.fx5-calc-tab')].map(b => b.textContent.replace(/^\\d+\\s*/, ''));
          });
          return out;
        }""")
        ok("계산 4탭 — 12-09·12-10 전 항목", grade4_ok, json.dumps(grade4))
        ok("계산 4탭 이름 = 공식·대입·중간 전개·검산",
           all(len(t) == 4 and t[2] == "중간 전개" and t[3] == "검산" for t in grade4_tabs.values() if t),
           json.dumps(grade4_tabs, ensure_ascii=False))
        ok("미니 목차", pg.locator("#fx5Toc li").count() >= 8, str(pg.locator("#fx5Toc li").count()))
        ok("개정 뱃지", openp.locator(".fx5-rev").count() >= 1, str(openp.locator(".fx5-rev").count()))
        ok("표 안내 1줄 × 10표", openp.locator(".tbl-tip").count() == 10,
           str(openp.locator(".tbl-tip").count()))

        before = openp.locator(".ch-sec:not([hidden])").count()
        pg.fill("#fx5StudyQ", "축적")
        pg.wait_for_timeout(250)
        after = openp.locator(".ch-sec:not([hidden])").count()
        ok("교안 검색이 절을 좁힘", after < before, f"{before} → {after}")
        pg.fill("#fx5StudyQ", "")
        pg.wait_for_timeout(200)

        # ── 시뮬레이터 프리셋 (데이터 파일 + 화면) ──────────────
        presets = json.load(open(os.path.join(ROOT, "data", "sim-presets.json"), encoding="utf-8"))
        sims = presets.get("sims") or {}
        ok("프리셋 스키마", presets.get("schema") == "fire-quiz/sim-presets@1", str(presets.get("schema")))
        need = {"adt1", "adt2", "adt3", "pw1", "pw2", "pw3", "gasSim", "hy1", "hy2", "hy3"}
        ok("프리셋 10종(기존 7 + 오늘 3)", need.issubset(set(sims)), str(sorted(set(sims))))
        ok("프리셋마다 단골 오답·합격 기준",
           all(isinstance(v.get("bad"), dict) and isinstance(v.get("good"), dict) for v in sims.values()))
        ok("프리셋이 화면에 실림(data-fx5-sim-presets)",
           pg.evaluate("() => !!(window.FX5STUDY && window.FX5STUDY.presets && window.FX5STUDY.presets.hy1)"))

        roots = pg.evaluate("""() => {
          const p = document.querySelector('.round-panel:not([hidden])');
          return [...p.querySelectorAll('.pw-sim, .gas-sim')].map(el => el.id).filter(Boolean);
        }""")
        ok("열린 회차 시뮬 3개(hy1~hy3)", roots == ["hy1", "hy2", "hy3"], json.dumps(roots))
        for sid in roots:
            box = openp.locator(f"#{sid}")
            ok(f"{sid} 빠른 버튼", box.locator(f"[data-sim-bad='{sid}']").count() == 1
               and box.locator(f"[data-sim-good='{sid}']").count() == 1)
            before_txt = box.inner_text()
            box.locator(f"[data-sim-bad='{sid}']").click()
            pg.wait_for_timeout(400)
            bad_txt = box.inner_text()
            box.locator(f"[data-sim-good='{sid}']").click()
            pg.wait_for_timeout(400)
            good_txt = box.inner_text()
            ok(f"{sid} 단골 오답이 화면을 바꿈", bad_txt != before_txt)
            ok(f"{sid} 합격 기준이 다시 바꿈", good_txt != bad_txt)

        # 값까지 확인 — 오늘 회차의 세 시뮬
        openp.locator("[data-sim-bad='hy1']").click()
        pg.wait_for_timeout(300)
        n_max = text_of(pg, "#hy1Nmax")
        n_cal = text_of(pg, "#hy1Ncal")
        ok("hy1 단골 오답 — 3개를 설치해도 계산은 2개", n_max == "3" and n_cal == "2", f"최대 {n_max} · 계산 {n_cal}")
        openp.locator("[data-sim-good='hy1']").click()
        pg.wait_for_timeout(300)
        ok("hy1 합격 기준 — 요구량 5.2 ㎥", text_of(pg, "#hy1Vw") == "5.2", text_of(pg, "#hy1Vw"))

        openp.locator("[data-sim-bad='hy2']").click()
        pg.wait_for_timeout(300)
        v_bad = text_of(pg, "#hy2V")
        openp.locator("[data-sim-good='hy2']").click()
        pg.wait_for_timeout(300)
        v_good = text_of(pg, "#hy2V")
        ok("hy2 체절 1.50배는 실패", "실패" in v_bad or "초과" in v_bad, v_bad)
        ok("hy2 1.40배는 충족", "충족" in v_good, v_good)

        openp.locator("[data-sim-bad='hy3']").click()
        pg.wait_for_timeout(500)
        c_bad = text_of(pg, "#hy3ChipJ")
        openp.locator("[data-sim-good='hy3']").click()
        pg.wait_for_timeout(500)
        c_good = text_of(pg, "#hy3ChipJ")
        ok("hy3 50 m·0.60 ㎫는 하한 미달", "미달" in c_bad, c_bad)
        ok("hy3 40 m·0.80 ㎫는 하한 충족", "충족" in c_good, c_good)

        # ── 약점 절만 보기 — 다른 회차 약점으로 점프 ─────────────
        pg.evaluate("""() => {
          localStorage.setItem('fire_pe_wrong_v1', JSON.stringify([
            { round: '2026-12-09 오후', ref: '(12-09 ::13 · 경계구역 축적)', topic: '경계구역 축적' }
          ]));
        }""")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(2400)
        wn = text_of(pg, "#fx5WeakN")
        ok("오답 이력 → 약점 절 계산", wn != "0", wn)
        jump = pg.locator("#fx5WeakJump")
        ok("이전 회차 약점 카드(열린 회차 약점 0절)", jump.is_visible() and "2026-12-09" in jump.inner_text(),
           jump.inner_text()[:60] if jump.count() else "카드 없음")
        chip = jump.locator("[data-weak-round='2026-12-09']").first
        ok("약점 칩에 절 번호", chip.count() == 1 and re.search(r"\d{1,2}\.\d", chip.inner_text()) is not None,
           chip.inner_text() if chip.count() else "")
        chip.click()
        pg.wait_for_timeout(900)
        ok("약점 칩 → 12-09 회차로 점프", panel(pg, "2026-12-09").is_visible())
        ok("점프한 회차에서 약점 필터", pg.evaluate("() => !!window.FX5STUDY && !!window.FX5STUDY.weakNums"))
        pg.click("#fx5WeakBtn")
        pg.wait_for_timeout(300)
        weak_shown = pg.locator('.round-panel[data-round-id="2026-12-09"] .ch-sec:not([hidden])').count()
        ok("약점 절만 보기 필터", 0 < weak_shown < 8, str(weak_shown))
        pg.click("#fx5WeakBtn")
        pg.wait_for_timeout(200)

        # ── 12-09 검수표 마운트 ───────────────────────────────
        mount = pg.locator('[data-inspection-mount][data-inspection-src="#fx-inspection-data-1209"]')
        ok("12-09 검수표 마운트", mount.count() == 1, str(mount.count()))
        btn = mount.locator("[data-inspection-btn]")
        ok("12-09 검수표 버튼이 데이터를 물려받음",
           btn.count() == 1 and btn.first.get_attribute("data-inspection-src") == "#fx-inspection-data-1209",
           btn.first.get_attribute("data-inspection-src") if btn.count() else "버튼 없음")
        btn.first.click()
        pg.wait_for_timeout(500)
        title = text_of(pg, "#fxInspectTitle")
        rows = pg.locator(".fx-inspect-table tbody tr").count()
        ok("12-09 검수표가 12-09 내용", "12-09" in title, title)
        ok("검수표 항목 그려짐", rows >= 3, str(rows))
        pg.locator(".fx-inspect-x").click()
        pg.wait_for_timeout(300)
        ok("검수표 닫힘", pg.locator(".fx-inspect-modal").count() == 0)

        # ── 과거 회차 지연 로드 (2026-12-10 경량화) ───────────
        print("\n[교안 · 과거 회차]")
        p08 = panel(pg, "2026-12-08")
        ok("열기 전에는 빈 껍데기", p08.count() == 1 and p08.locator(".ch-sec").count() == 0,
           str(p08.locator(".ch-sec").count()))
        head = pg.locator("#roundChips .rt-toggle").first
        if head.count() and not pg.evaluate("() => document.getElementById('roundChips').classList.contains('is-open')"):
            head.click()
            pg.wait_for_timeout(300)
        chip8 = pg.locator('#roundChips [data-round="2026-12-08"]')
        ok("회차 칩에 제목(색인)", chip8.count() == 1 and "분말소화설비" in chip8.inner_text(),
           chip8.inner_text() if chip8.count() else "칩 없음")
        chip8.click()
        pg.wait_for_timeout(1400)
        ok("칩 → 8회차 패널을 받아 채움", p08.get_attribute("data-loaded") == "1" and p08.locator(".ch-sec").count() == 8,
           f"loaded={p08.get_attribute('data-loaded')} · 절 {p08.locator('.ch-sec').count()}")
        ok("8회차 패널이 화면에", p08.is_visible())
        ok("제목·상단 배지도 8회차", "2026-12-08" in text_of(pg, "#roundBadge"), text_of(pg, "#roundBadge"))
        ok("8회차 시뮬레이터(pw1) 빠른 버튼", p08.locator("[data-sim-bad='pw1']").count() == 1,
           str(p08.locator("[data-sim-bad='pw1']").count()))
        if p08.locator("[data-sim-bad='pw1']").count():
            box = p08.locator("#pw1")
            before_txt = box.inner_text()
            box.locator("[data-sim-bad='pw1']").click()
            pg.wait_for_timeout(400)
            ok("8회차 시뮬 프리셋이 화면을 바꿈", box.inner_text() != before_txt)
        ok("8회차 표·조문 뱃지 스캔", p08.locator(".fx-clause").count() > 0,
           str(p08.locator(".fx-clause").count()))
        ok("8회차 미니 목차가 새로 그려짐", "2026-12-08" in text_of(pg, "#fx5Toc"))
        # 오프라인에서도 한 번 받은 조각은 스스로 서비스워커 캐시에서 온다 — 재방문(캐시) 확인
        pg.evaluate("() => setRound('2026-12-10')")
        pg.wait_for_timeout(400)
        pg.evaluate("() => setRound('2026-12-08')")
        pg.wait_for_timeout(600)
        ok("다시 열어도 그대로(재요청 없이 유지)", p08.locator(".ch-sec").count() == 8 and p08.is_visible(),
           str(p08.locator(".ch-sec").count()))

        # ── 약점 절 점프 — 아직 열지 않은 과거 회차(12-08)로 ──
        pg.evaluate("""() => {
          localStorage.removeItem('fire_pe_wrong_v1');
          localStorage.setItem('fire_quiz_wrong_v1', JSON.stringify([
            { round: '2026-12-08 오후', ref: '(12.3 정압작동)', topic: '축압식 가압식' }
          ]));
        }""")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(2400)
        jump2 = pg.locator("#fx5WeakJump")
        ok("색인으로 열지 않은 회차 약점 찾기", jump2.is_visible() and "2026-12-08" in jump2.inner_text(),
           jump2.inner_text()[:60] if jump2.count() else "카드 없음")
        wchip = jump2.locator("[data-weak-round='2026-12-08']").first
        ok("약점 칩에 절 번호", wchip.count() == 1 and re.search(r"12\.\d", wchip.inner_text()) is not None,
           wchip.inner_text() if wchip.count() else "")
        wchip.click()
        pg.wait_for_timeout(900)
        ok("약점 점프 — 조각 회차를 받아 연다",
           panel(pg, "2026-12-08").is_visible() and panel(pg, "2026-12-08").locator(".ch-sec").count() == 8,
           f"절 {panel(pg, '2026-12-08').locator('.ch-sec').count()}")
        ok("점프한 절이 강조됨", pg.locator(".round-panel[data-round-id='2026-12-08'] .fx5-flash").count() >= 1,
           str(pg.locator(".fx5-flash").count()))
        ok("점프한 절이 화면 안", p08.is_visible() and p08.locator("#s123").is_visible())
        ctx.close()

        # ── 갤럭시 탭 S10 울트라 — 세로 900 · 가로 1480 ───────────
        print("\n[교안 · 태블릿 S10 울트라]")
        for w, h, tag in ((900, 1400, "세로 900"), (1480, 925, "가로 1480")):
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": w, "height": h})
                ctx.add_init_script(
                    "try{localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199',exp:Date.now()+86400000}));"
                    "localStorage.setItem('fx_theme','" + theme + "');}catch(e){}"
                )
                pg2 = ctx.new_page()
                pg2.on("pageerror", lambda e: errors.append(f"study-{w}-{theme}: " + str(e)))
                pg2.goto(f"http://127.0.0.1:{PORT}/study.html", wait_until="load", timeout=45000)
                pg2.wait_for_timeout(2200)
                m = pg2.evaluate("""() => {
                  const r = el => el ? Math.round(el.getBoundingClientRect().width) : 0;
                  const p = document.querySelector('.round-panel:not([hidden])');
                  const c = p.querySelector('.card').getBoundingClientRect();
                  return {
                    vw: innerWidth, doc: document.documentElement.scrollWidth,
                    card: Math.round(c.width), left: Math.round(c.left),
                    right: Math.round(innerWidth - c.right),
                    bar: r(document.querySelector('.fx5-studybar')),
                    chips: r(document.getElementById('roundChips')),
                    pairs: r(p.querySelector('.fx5-pairs')),
                    calc: r(p.querySelector('.fx5-calc')),
                    sim: r(p.querySelector('.pw-sim, .hy-sim, .sim-wrap'))
                  };
                }""")
                ok(f"{tag} {theme} — 가로 남침 없음", m["doc"] == m["vw"], f"{m['doc']} > {m['vw']}")
                ok(f"{tag} {theme} — 본문 가운데 정렬", abs(m["left"] - m["right"]) <= 2,
                   f"좌 {m['left']} · 우 {m['right']}")
                ok(f"{tag} {theme} — 본문 860px 한 기둥", m["card"] == 860, str(m["card"]))
                ok(f"{tag} {theme} — 숫자 짝·검색줄도 같은 폭",
                   abs(m["pairs"] - m["card"]) <= 2 and abs(m["bar"] - m["card"]) <= 2,
                   f"짝 {m['pairs']} · 검색줄 {m['bar']} · 본문 {m['card']}")
                ok(f"{tag} {theme} — 회차 목록도 같은 폭", abs(m["chips"] - m["card"]) <= 2, str(m["chips"]))
                ok(f"{tag} {theme} — 계산 카드는 본문 안", 0 < m["calc"] <= m["card"], f"{m['calc']} / {m['card']}")
                if w == 900:
                    # 조각 회차도 같은 폭·넘침 없이 열린다
                    pg2.evaluate("() => setRound('2026-12-06')")
                    pg2.wait_for_timeout(1500)
                    m2 = pg2.evaluate("""() => {
                      const p = document.querySelector('.round-panel:not([hidden])');
                      const c = p.querySelector('.card').getBoundingClientRect();
                      return { doc: document.documentElement.scrollWidth, vw: innerWidth,
                               card: Math.round(c.width), secs: p.querySelectorAll('.ch-sec').length,
                               sim: Math.round((p.querySelector('.mist-sim') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width) };
                    }""")
                    ok(f"{tag} — 조각 회차(12-06)도 같은 폭·넘침 없음",
                       m2["doc"] == m2["vw"] and m2["card"] == 860 and m2["secs"] == 9,
                       json.dumps(m2))
                ctx.close()

        # ── 라디오 ─────────────────────────────────────────
        print("\n[라디오]")
        ctx, pg = page_for("radio.html", wait=2200)
        ok("플레이어 도구(회차마다 1개)", pg.locator(".fx5-rp").count() >= 11, str(pg.locator(".fx5-rp").count()))
        ok("배속 3단", pg.locator("#ep-1209 [data-rp-speed] option").count() == 3,
           str(pg.locator("#ep-1209 [data-rp-speed] option").count()))
        ok("수면 타이머 4단", pg.locator("#ep-1209 [data-rp-sleep] option").count() == 4,
           str(pg.locator("#ep-1209 [data-rp-sleep] option").count()))
        ok("수치 미니표 7행", pg.locator("#ep-1209 .fx-radio-mini-tbl tbody tr").count() == 7,
           str(pg.locator("#ep-1209 .fx-radio-mini-tbl tbody tr").count()))
        ok("구술 인출 3문항", pg.locator("#ep-1209 .fx-radio-recall li").count() == 3,
           str(pg.locator("#ep-1209 .fx-radio-recall li").count()))
        ok("←15/→15 버튼", pg.locator("#ep-1209 [data-rp-skip]").count() == 2)
        ok("이 마당 반복", pg.locator("#ep-1209 [data-rp-repeat]").count() == 1)
        ok("구간 북마크", pg.locator("#ep-1209 [data-rp-bm]").count() == 1)
        # 검수표 마운트 — 중복 id 없이 회차마다 하나
        ok("검수표 마운트 중복 id 없음", pg.locator("#inspectionReportMount").count() == 0,
           str(pg.locator("#inspectionReportMount").count()))
        ok("검수표 마운트 4개", pg.locator("[data-inspection-mount]").count() == 4,
           str(pg.locator("[data-inspection-mount]").count()))
        ok("검수표 버튼 4개", pg.locator("[data-inspection-mount] [data-inspection-btn]").count() == 4,
           str(pg.locator("[data-inspection-mount] [data-inspection-btn]").count()))
        ctx.close()

        # ── 서술형 ─────────────────────────────────────────
        print("\n[서술형]")
        ctx, pg = page_for("essay.html", wait=2200)
        ok("감점 포인트 3선", pg.locator(".penalty li").count() == 3, str(pg.locator(".penalty li").count()))
        ok("25분 페이스메이커", pg.locator("[data-pace]").count() >= 1)
        rows_n = pg.locator("[data-pace-row]").count()
        ok("timePlan 7구간", rows_n == 7, str(rows_n))
        c0 = pg.locator("[data-pace-clock]").first.inner_text()
        pg.locator("[data-pace-start]").first.click()
        pg.wait_for_timeout(1300)
        c1 = pg.locator("[data-pace-clock]").first.inner_text()
        ok("타이머가 실제로 돎", c0 != c1, c0 + " → " + c1)
        pg.fill("#esSearchQ", "경계구역")
        pg.wait_for_timeout(250)
        ok("서술형 검색", pg.locator("#esSearchCount").inner_text().strip() != "")
        ok("NFSC 501A 폐지 기준 병기", "(폐지 기준)" in pg.content())
        ctx.close()

        # ── 웹툰 JSON 파싱 (파일에서 함수 원문을 그대로 떼어 실행) ──
        print("\n[웹툰 · 문자열 JSON 파싱]")
        ctx, pg = page_for("preview-private.html", wait=800)
        src = open(os.path.join(ROOT, "preview-private.html"), encoding="utf-8").read()
        fn = re.search(r"(function parseJSONish\(v\) \{[\s\S]*?)(?=function normCompare)", src)
        ok("parseJSONish 함수 존재", bool(fn))
        if fn:
            broken = ('{"title":"왜 1개만 시험하면 속는가",'
                      '"steps":[{"k":"단독","v":"130 L/min"},{"k":"합동","v":"260 L/min"},')
            got = pg.evaluate(
                "([brokenText]) => { " + fn.group(1) + """
                  const s = '{"title":"왜 1개만 시험하면 속는가","steps":[{"k":"단독","v":"130 L/min"}]}';
                  const o = parseJSONish(s);
                  const arr = parseJSONish('[1,2,3]');
                  const plain = parseJSONish('그냥 문장');
                  const bad = parseJSONish('{깨진');
                  const rep = brokenText ? parseJSONish(brokenText) : null;
                  return [typeof o, o && o.title, Array.isArray(arr), plain, bad, rep && rep.title, rep && Array.isArray(rep.steps) ? rep.steps.length : 0];
                }""",
                [broken],
            )
            ok("문자열 JSON → 객체", got[0] == "object" and got[1] == "왜 1개만 시험하면 속는가", json.dumps(got, ensure_ascii=False))
            ok("배열 JSON → 배열", got[2] is True)
            ok("일반 문장은 그대로", got[3] == "그냥 문장")
            ok("깨진 JSON 은 원문을 내보내지 않음(null)", got[4] is None)
            ok("깨진 회차 JSON(합성) 도 제목·단계만 건져 카드로", bool(got[5]) and got[6] >= 2, json.dumps(got[5:], ensure_ascii=False))
        ctx.close()

        # ── 복습 카드: 해당 절·시뮬·서술형 1탭 + 근거 조항 먼저 ──
        print("\n[복습 카드]")
        ctx, pg = page_for("index.html", wait=2600)
        pg.click("#tabReview")
        pg.wait_for_timeout(1800)
        links = pg.locator(".fx-sec-links").count()
        if links:
            ok("해당 절 칩", links > 0, str(links))
            ok("시뮬 1탭 링크", pg.locator(".fx-sec-btn--sim").count() > 0, str(pg.locator(".fx-sec-btn--sim").count()))
            ok("서술형 1탭 링크", pg.locator(".fx-sec-btn--essay").count() > 0, str(pg.locator(".fx-sec-btn--essay").count()))
            pg.locator("[data-rev-clauses]").first.click()
            pg.wait_for_timeout(300)
            ok("근거 조항 칩", pg.locator(".rev-clauses.on span").count() > 0)
            ok("해설은 처음에 접힘", "is-gated" in (pg.locator("[id^='rev-exp-']").first.get_attribute("class") or ""))
            pg.locator("[data-rev-explain]").first.click()
            pg.wait_for_timeout(300)
            ok("전체 해설 열기", "is-gated" not in (pg.locator("[id^='rev-exp-']").first.get_attribute("class") or ""))
        else:
            ok("복습 카드(서버 오답 없음 — 건너뜀)", True)
        ctx.close()

        # ── 공통: FX5 · AI 해설 모음 완료 필터 ─────────────
        print("\n[공통]")
        ctx, pg = page_for("home.html", wait=1500)
        ok("FX5 도구 로드", pg.evaluate("() => !!(window.FX5 && FX5.clauses && FX5.search)"))
        cl = pg.evaluate("() => FX5.clauses('NFTC 203 2.4.3 과 2.2.2 단서, § 5.7')")
        ok("근거 조항 추출", any("203" in c for c in cl) and any("2.2.2" in c for c in cl), json.dumps(cl, ensure_ascii=False))
        pg.click("[data-fx-aihub-open]")
        pg.wait_for_timeout(900)
        ok("AI 해설 완료 필터 칩", pg.locator("[data-ai-hub-only-done]").count() == 1)
        if pg.locator("[data-ai-hub-only-done]").count():
            pg.click("[data-ai-hub-only-done]")
            pg.wait_for_timeout(300)
            ok("완료 필터 토글", pg.locator("[data-ai-hub-only-done]").get_attribute("aria-pressed") == "true")
        ctx.close()

        browser.close()
    httpd.shutdown()

    if errors:
        print("\n페이지 예외:")
        for e in errors:
            print("  ", e)
    print(f"\n통과 {len(PASS)} · 실패 {len(FAIL)}")
    if FAIL:
        for f in FAIL:
            print("  ❌", f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
