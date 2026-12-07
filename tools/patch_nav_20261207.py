#!/usr/bin/env python3
"""2026-12-07 1차 패치 · 1번 — 전 페이지 상단 탭을 한 가지 순서·라벨로 통일한다.

순서(확정): 🏠 홈 → ⏱️ 공부시간 → 📚 오늘의 공부 → 🎧 라디오 → 🔥 화안기
            → 📝 기술사 → ✍️ 서술형 → 🎨 예습 웹툰   (+ 보조 도구 🧮 계산기 · 💡 해설)

· 모든 페이지의 <nav class="pagenav"> 블록을 같은 내용으로 다시 쓴다.
· 페이지마다 '지금 보고 있는 탭'만 .on + aria-current="page" 로 표시한다.
· data-fx-no-timer 같은 페이지 고유 속성은 그대로 보존한다.
· 탭 줄이 없는 standalone 페이지(offline.html, webtoon-*-pilots.html)는 건드리지 않는다.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TABS = [
    ("home", "nav-badge nav-badge--home", "home.html", "🏠 홈", ""),
    ("study-time", "nav-badge nav-badge--study", "https://insuyun0731.github.io/study-tracker/?v=27",
     "⏱️ 공부시간", ' title="공부시간 트래커로 이동"'),
    ("study", "nav-badge", "study.html", "📚 오늘의 공부", ""),
    ("radio", "nav-badge", "radio.html", "🎧 라디오", ""),
    ("quiz", "nav-badge", "./", "🔥 화안기", ""),
    ("pe", "nav-badge", "pe.html", "📝 기술사", ""),
    ("essay", "nav-badge", "essay.html", "✍️ 서술형", ""),
    ("preview", "nav-badge", "preview-private.html", "🎨 예습 웹툰", ""),
]

TOOLS = (
    '<button type="button" class="nav-badge nav-badge--tool" data-fx-calc-open '
    'aria-label="계산기 열기" aria-haspopup="dialog" aria-expanded="false" aria-controls="fxCalc" '
    'title="계산기 (사칙·괄호·√·x²·log·ln)"><span aria-hidden="true">🧮</span> 계산기</button>\n'
    '      <button type="button" class="nav-badge nav-badge--tool" data-fx-aihub-open '
    'aria-label="AI 해설 모음 열기" aria-haspopup="dialog" '
    'title="AI 해설 모음 — 요청·완료된 심화 해설을 한눈에"><span aria-hidden="true">💡</span> 해설</button>'
)

# 파일 → 지금 탭
ACTIVE = {
    "home.html": "home",
    "study.html": "study",
    "radio.html": "radio",
    "index.html": "quiz",
    "pe.html": "pe",
    "essay.html": "essay",
    "preview-private.html": "preview",
    "preview.html": "preview",
    "preview-1129.html": "preview",
    "preview-1130.html": "preview",
    "preview-1201.html": "preview",
    "preview-1202.html": "preview",
    "preview-1203.html": "preview",
    "preview-1204-1.html": "preview",
    "preview-1204-2.html": "preview",
    "preview-1205.html": "preview",
}

# 탭 줄이 없는 standalone 페이지 — 손대지 않는다
SKIP = {"offline.html", "webtoon-pilots-1205.html", "webtoon-weekday-pilots.html"}


def build(active: str, extra_attr: str) -> str:
    rows = []
    for key, cls, href, label, attr in TABS:
        on = key == active
        c = cls + (" on" if on else "")
        cur = ' aria-current="page"' if on else ""
        rows.append(f'      <a class="{c}" href="{href}"{attr}{cur}>{label}</a>')
    body = "\n".join(rows)
    return (
        f'<nav class="pagenav" aria-label="학습 페이지 이동"{extra_attr}>\n'
        f"{body}\n"
        '      <span class="nav-sep" aria-hidden="true"></span>\n'
        f"      {TOOLS}\n"
        "    </nav>"
    )


NAV_RE = re.compile(r'<nav class="pagenav"[^>]*>.*?</nav>', re.S)
ATTR_RE = re.compile(r'<nav class="pagenav"([^>]*)>')


def main() -> int:
    changed, skipped = [], []
    for path in sorted(ROOT.glob("*.html")):
        if path.name in SKIP:
            skipped.append(path.name)
            continue
        src = path.read_text(encoding="utf-8")
        m = NAV_RE.search(src)
        if not m:
            skipped.append(path.name)
            continue
        head = ATTR_RE.search(m.group(0)).group(1)
        extra = " data-fx-no-timer" if "data-fx-no-timer" in head else ""
        new = build(ACTIVE.get(path.name, ""), extra)
        out = src[: m.start()] + new + src[m.end():]
        if out != src:
            path.write_text(out, encoding="utf-8")
            changed.append(path.name)
    print("changed:", len(changed))
    for c in changed:
        print("  ·", c)
    print("skipped (탭 줄 없음):", ", ".join(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
