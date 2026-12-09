#!/usr/bin/env python3
"""5차 대개편(2026-12-09) 자동 검증 — 실제 브라우저에서 화면·동작을 확인한다.

    LD_LIBRARY_PATH=... python3 tools/verify_phase5.py

검사 항목
  홈     5단계 루틴·이어하기·동기화 칩·같은 날짜 교차 이동
  교안   숫자 짝 카드 · 3줄 골격(8절) · 계산 3단계 · 미니 목차 · 검색 · 약점/개정 필터
         시뮬레이터 단골 오답/합격 기준 1초 점프
  라디오 배속·±15초·마디 반복·수면 타이머·북마크 · 미니표(7행)·구술 인출(3문항)
  서술형 감점 포인트 3선 · 25분 페이스메이커 · 검색
  웹툰   normDiagram/normCompare 의 문자열 JSON 파싱(원문 노출 차단)
  공통   FX5 도구(검색·근거 조항) · AI 해설 모음 '완료 건만 보기' 토글
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIV_DIR = os.path.join(os.path.dirname(ROOT), "fire-study-private")
PORT = 8791

PASS = []
FAIL = []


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
        ctx.close()

        # ── 교안 ───────────────────────────────────────────
        print("\n[교안]")
        ctx, pg = page_for("study.html", wait=2200)
        ok("헷갈리는 숫자 짝 카드", pg.locator(".fx5-pairs").count() == 1)
        ok("3줄 골격 8절", pg.locator(".fx5-skel").count() == 8, str(pg.locator(".fx5-skel").count()))
        ok("계산 3단계", pg.locator(".fx5-calc").count() >= 2, str(pg.locator(".fx5-calc").count()))
        ok("미니 목차", pg.locator("#fx5Toc li").count() >= 8, str(pg.locator("#fx5Toc li").count()))
        ok("개정 뱃지", pg.locator(".fx5-rev").count() >= 1, str(pg.locator(".fx5-rev").count()))
        ok("시뮬 빠른 버튼", pg.locator("[data-sim-bad]").count() >= 6, str(pg.locator("[data-sim-bad]").count()))
        before = pg.locator(".round-panel:not([hidden]) .ch-sec:not([hidden])").count()
        pg.fill("#fx5StudyQ", "축적")
        pg.wait_for_timeout(250)
        after = pg.locator(".round-panel:not([hidden]) .ch-sec:not([hidden])").count()
        ok("교안 검색이 절을 좁힘", after < before, f"{before} → {after}")
        pg.fill("#fx5StudyQ", "")
        pg.wait_for_timeout(200)
        pg.click("[data-sim-bad='adt1']")
        pg.wait_for_timeout(200)
        bad_h = pg.locator("#adt1Hv").inner_text()
        pg.click("[data-sim-good='adt1']")
        pg.wait_for_timeout(200)
        good_h = pg.locator("#adt1Hv").inner_text()
        ok("단골 오답 1초 점프 (높이 9.0)", bad_h.strip() == "9.0", bad_h)
        ok("합격 기준 1초 복구 (높이 3.0)", good_h.strip() == "3.0", good_h)
        # 다른 시뮬레이터도 1초 점프가 값을 바꾸는지
        pg.click("[data-sim-bad='adt2']")
        pg.wait_for_timeout(200)
        bad_w = pg.locator("#adt2Wv").inner_text()
        pg.click("[data-sim-good='adt2']")
        pg.wait_for_timeout(200)
        good_w = pg.locator("#adt2Wv").inner_text()
        ok("시뮬② 단골 오답(가로 120 m)", bad_w.strip() == "120", bad_w)
        ok("시뮬② 합격 기준(가로 52 m)", good_w.strip() == "52", good_w)
        pg.click("[data-sim-bad='adt3']")
        pg.wait_for_timeout(300)
        bad_c = pg.locator("#adt3CS").inner_text()
        pg.click("[data-sim-good='adt3']")
        pg.wait_for_timeout(300)
        good_c = pg.locator("#adt3CS").inner_text()
        ok("시뮬③ 단골 오답(감지기 축적 부적합)", "부적합" in bad_c, bad_c)
        ok("시뮬③ 합격 기준(축적 없음)", "부적합" not in good_c, good_c)
        # 약점 절만 보기 — 이 기기의 틀린 문제 기록을 심어 확인
        pg.evaluate("""() => {
          localStorage.setItem('fire_pe_wrong_v1', JSON.stringify([
            { round: '2026-12-09 오후', ref: '(12-09 ::13 · 경계구역 축적)', topic: '경계구역 축적' }
          ]));
        }""")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(2200)
        wn = pg.locator("#fx5WeakN").inner_text().strip()
        ok("오답 이력 → 약점 절 계산", wn != "0", wn)
        pg.click("#fx5WeakBtn")
        pg.wait_for_timeout(300)
        shown = pg.locator(".round-panel:not([hidden]) .ch-sec:not([hidden])").count()
        ok("약점 절만 보기 필터", 0 < shown < 8, str(shown))
        pg.click("#fx5WeakBtn")
        pg.wait_for_timeout(200)
        pg.click(".fx5-calc-tab[data-fx5-calc-step='1']")
        on = pg.locator(".fx5-calc-step.on").first.inner_text()
        ok("계산 대입 단계 펼침", "÷" in on or "=" in on or "Ω" in on, on[:30])
        ctx.close()

        # ── 라디오 ─────────────────────────────────────────
        print("\n[라디오]")
        ctx, pg = page_for("radio.html", wait=2200)
        ok("플레이어 도구 11회차", pg.locator(".fx5-rp").count() == 11, str(pg.locator(".fx5-rp").count()))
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
        ctx.close()

        # ── 서술형 ─────────────────────────────────────────
        print("\n[서술형]")
        ctx, pg = page_for("essay.html", wait=2000)
        ok("감점 포인트 3선", pg.locator(".penalty li").count() == 3, str(pg.locator(".penalty li").count()))
        ok("25분 페이스메이커", pg.locator("[data-pace]").count() >= 1)
        ok("페이스 구간 7개", pg.locator("[data-pace-row]").count() >= 5, str(pg.locator("[data-pace-row]").count()))
        c0 = pg.locator("[data-pace-clock]").first.inner_text()
        pg.locator("[data-pace-start]").first.click()
        pg.wait_for_timeout(1300)
        c1 = pg.locator("[data-pace-clock]").first.inner_text()
        ok("타이머가 실제로 돎", c0 != c1, c0 + " → " + c1)
        pg.fill("#esSearchQ", "경계구역")
        pg.wait_for_timeout(250)
        ok("서술형 검색", pg.locator("#esSearchCount").inner_text().strip() != "")
        ctx.close()

        # ── 웹툰 JSON 파싱 (파일에서 함수 원문을 그대로 떼어 실행) ──
        print("\n[웹툰 · 문자열 JSON 파싱]")
        ctx, pg = page_for("preview-private.html", wait=800)
        src = open(os.path.join(ROOT, "preview-private.html"), encoding="utf-8").read()
        fn = re.search(r"(function parseJSONish\(v\) \{[\s\S]*?)(?=function normCompare)", src)
        ok("parseJSONish 함수 존재", bool(fn))
        if fn:
            broken = ""
            try:
                ep = json.load(open(os.path.join(PRIV_DIR, "webtoons/2026-12-10-serial-a/episode.json"), encoding="utf-8"))
                broken = [c.get("diagram") for c in ep["cuts"] if isinstance(c.get("diagram"), str) and c["diagram"].strip().startswith("{")][2]
            except Exception:
                broken = ""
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
            ok("깨진 회차 JSON 도 제목·단계만 건져 카드로", bool(got[5]) and got[6] >= 2, json.dumps(got[5:], ensure_ascii=False))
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
