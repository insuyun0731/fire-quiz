#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-11 UI 개선 검증 — 글자 크기 · 배경음 이어듣기 · 자동 나레이션 차단.

    python3 tools/verify_20261211_ui.py

브라우저 없이 돌아가는 정적 검사다(로컬 Chromium 이 없는 환경).
  1  주요 페이지에 글자 크기 자산(link/js)·data-fxt 가 붙었는가
  2  글자 크기 CSS — 3단계 · 본문/표/줄간격 기준을 넘는가
  3  글자 크기 JS — 저장·복원·3단계 손잡이
  4  배경음 — 모든 주요 페이지에 연결 · 재생 상태 저장/복원 · 제스처 폴백 ·
     탭 하나만 재생 · 곡 위치 이어붙임
  5  자동 나레이션 — 페이지 첫 터치 전 speak 차단 · 기본값 꺼짐
  6  sw.js 캐시 버전·새 자산
  7  JS 문법(esprima)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["home.html", "study.html", "index.html", "essay.html", "pe.html",
         "calc.html", "review.html", "radio.html", "study-sim-demo.html",
         "preview-private.html"]
ROUNDS = ["data/study-rounds/%s.html" % d for d in (
    "2026-12-09", "2026-12-08", "2026-12-07", "2026-12-06", "2026-12-05",
    "2026-12-04", "2026-12-03", "2026-12-02", "2026-12-01", "2026-11-30",
    "2026-11-29")]

fails, oks = [], []


def ok(msg, extra=""):
    oks.append(msg)
    print("  OK  " + msg + ((" — " + str(extra)) if extra != "" else ""))


def bad(msg, extra=""):
    fails.append(msg)
    print("  ✗   " + msg + ((" — " + str(extra)) if extra != "" else ""))


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def main():
    print("\n【1】 주요 페이지 — 글자 크기 자산 연결")
    for p in PAGES:
        s = read(p)
        miss = []
        if 'assets/fx-readability.css' not in s:
            miss.append("css")
        if 'assets/fx-readability.js' not in s:
            miss.append("js")
        if 'data-fxt="1"' not in s:
            miss.append("html[data-fxt]")
        if miss:
            bad(p + " 글자 크기 자산 누락", ",".join(miss))
        else:
            ok(p)

    print("\n【2】 글자 크기 CSS — 3단계 · 기준 크기")
    css = read("assets/fx-readability.css")
    for lv in ("0", "1", "2"):
        if 'html[data-fxt="%s"]' % lv in css:
            ok("3단계 규칙 data-fxt=%s" % lv)
        else:
            bad("3단계 규칙 누락", lv)
    m = re.search(r"--fx-body:\s*([0-9.]+)px", css)
    if m and float(m.group(1)) >= 16:
        ok("본문 기준", m.group(1) + "px")
    else:
        bad("본문 기준이 16px 미만", m.group(1) if m else "none")
    m = re.search(r"--fx-line:\s*([0-9.]+)", css)
    if m and float(m.group(1)) >= 1.75:
        ok("줄간격 기준", m.group(1))
    else:
        bad("줄간격이 1.75 미만")
    m = re.search(r"--fx-tbl:\s*([0-9.]+)px", css)
    if m and float(m.group(1)) >= 15:
        ok("표 기준", m.group(1) + "px")
    else:
        bad("표 기준이 15px 미만")
    if "@media (min-width: 768px)" in css:
        ok("태블릿·데스크톱에서 한 단계 더 크게")
    else:
        bad("태블릿 미디어쿼리 없음")
    if ".pw-narr" in css and "11.2px" in css:
        ok("시뮬레이터 조작부는 원래 크기 유지")
    else:
        bad("시뮬레이터 글자 크기 보호 규칙 없음")

    print("\n【3】 글자 크기 JS — 저장·복원·손잡이")
    js = read("assets/fx-readability.js")
    for token, label in (("fx_text_size_v1", "저장 키"),
                         ("localStorage.setItem", "저장"),
                         ("data-fxt", "단계 적용"),
                         ("aria-pressed", "선택 상태 노출"),
                         ("storage", "다른 탭과 동기")):
        if token in js:
            ok(label)
        else:
            bad("글자 크기 JS — " + label + " 없음")

    print("\n【4】 배경음 — 페이지 연결 · 이어듣기")
    for p in PAGES:
        if 'assets/fx-ambient.js' in read(p):
            ok(p + " 연결")
        else:
            bad(p + " 에 fx-ambient.js 없음")
    amb = read("assets/fx-ambient.js")
    checks = [
        ("play: { bgm: !!state.want.bgm", "재생 상태 저장"),
        ("state.want.bgm = !!o.play.bgm", "재생 상태 복원"),
        ("armGesture", "제스처 폴백"),
        ("fx_ambient_owner_v1", "탭 하나만 재생"),
        ("fx_ambient_pos_v1", "곡 위치 이어붙임"),
        ("applySavedPos", "위치 되돌리기"),
        ("document.visibilityState", "탭 전환 처리"),
        ("pageshow", "뒤로가기 복원"),
    ]
    for token, label in checks:
        if token in amb:
            ok(label)
        else:
            bad("fx-ambient.js — " + label + " 없음")

    print("\n【5】 자동 나레이션 차단")
    st = read("study.html")
    if "if (!unlocked) return;" in st and "speechSynthesis" in st:
        ok("첫 터치 전 speak 차단 가드")
    else:
        bad("speak 차단 가드 없음")
    if 'ss.cancel();' in st.split("unlock")[0] or "ss.cancel()" in st:
        ok("열자마자 남은 낭독 끊기")
    else:
        bad("남은 낭독 끊기 없음")
    bad_files = []
    for p in ["study.html"] + ROUNDS:
        s = read(p)
        if re.search(r"\bvar on = true\b", s):
            bad_files.append((p, "var on = true"))
        if re.search(r"voiceOn = true", s):
            bad_files.append((p, "voiceOn = true"))
        if re.search(r"playing = true, voiceOn", s):
            bad_files.append((p, "playing = true"))
        if re.search(r'class="pw-btn on" id="\w*Voice"', s):
            bad_files.append((p, "내레이션 버튼 기본 ON"))
    if bad_files:
        for p, why in bad_files:
            bad(p + " — " + why)
    else:
        ok("교안·회차 전체 — 낭독 기본값 꺼짐 · 자동 재생 없음")
    # 내레이션 버튼은 기본 🔇
    on_btn = len(re.findall(r'id="\w*Voice" aria-pressed="false">🔇 내레이션', read("study.html")))
    if on_btn == 6:
        ok("study.html 내레이션 버튼 6개 기본 꺼짐", on_btn)
    else:
        bad("study.html 내레이션 버튼 기본값", on_btn)

    print("\n【6】 sw.js — 캐시 버전·새 자산")
    sw = read("sw.js")
    m = re.search(r'const VERSION = "([^"]+)"', sw)
    if m and re.match(r"2026-12-11[b-z]$", m.group(1)):
        ok("VERSION", m.group(1))
    else:
        bad("VERSION 이 올라가지 않음", m.group(1) if m else "none")
    for f in ("assets/fx-readability.js", "assets/fx-readability.css"):
        if f in sw:
            ok("CORE_URLS — " + f)
        else:
            bad("CORE_URLS 에 " + f + " 없음")

    print("\n【7】 JS 문법")
    try:
        import esprima
        for f in ("assets/fx-ambient.js", "assets/fx-readability.js"):
            esprima.parseScript(read(f))
            ok("parse " + f)
    except ImportError:
        print("  ..  esprima 없음 — 건너뜀")

    print("\n──────────────────────────────")
    print("통과 %d · 실패 %d" % (len(oks), len(fails)))
    if fails:
        print("실패 목록:")
        for f in fails:
            print("  - " + f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
