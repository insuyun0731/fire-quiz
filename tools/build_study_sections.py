#!/usr/bin/env python3
"""study.html 의 절(章節)을 뽑아 data/study-sections.json 을 만든다.

    python3 tools/build_study_sections.py            # 전체
    python3 tools/build_study_sections.py --check     # 쓰지 않고 통계만

용도
  · 문제 해설의 [📚 오늘의 공부 해당 절 보기] 버튼이 여는 모달의 본문.
  · fx.js 는 이 파일의 sections[] 만 읽어 (절 번호·제목·키워드·핵심 HTML) 을 얻는다.
  · 교안(study.html)이 새로 게시되면 이 스크립트를 다시 돌려 절 색인을 갱신한다.

추출 규칙
  · <section class="round-panel" data-round-id="YYYY-MM-DD"> 안의 <section class="ch-sec" id="sNNN"> 하나 = 절 1개.
  · 각 절에서 h2 의 <span class="sn">11.4</span> 를 절 번호로 쓴다.
  · 모달 본문은 '핵심'만 담는다 — 문단 최대 3개(각 900자), 표 최대 2개, 그림(svg) 최대 1개.
    절 전체를 그대로 넣으면 파일이 수 MB 가 되어 폰에서 느려진다.
"""
from __future__ import annotations

import html
import json
import re
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "study.html"
DST = ROOT / "data" / "study-sections.json"

ROUND_RE = re.compile(
    r'<section class="round-panel"[^>]*data-round-id="([0-9]{4}-[0-9]{2}-[0-9]{2})"[^>]*>'
)
SEC_RE = re.compile(r'<section class="ch-sec" id="(s[0-9]+)">(.*?)</section>', re.S)
H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
SN_RE = re.compile(r'<span class="sn">([0-9]+(?:\.[0-9]+)*)</span>')
TAG_RE = re.compile(r"<[^>]+>")
STOP = {
    "왜", "것", "이", "그", "수", "때", "더", "또", "및", "등", "위", "안", "속", "각", "한",
    "하는", "되는", "있다", "없다", "이다", "그리고", "그러나", "다만", "즉", "이때", "경우",
    "대한", "대해", "의한", "해서", "에서", "으로", "로는", "보다", "만큼", "같은", "다른",
    "이상", "미만", "이하", "한다", "된다", "아니라", "있는가", "때문", "따라서", "여기",
    "그것", "우리", "대상", "결과", "부분", "기준", "사용", "설치", "하나", "둘", "셋",
    "그래서", "함께", "있는", "가지", "자리", "설비", "사람", "시간", "확인", "검토", "유지",
}


def text_of(fragment: str) -> str:
    s = TAG_RE.sub(" ", fragment)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


PARTICLES = (
    "에서는", "에게서", "으로는", "에서", "으로", "까지", "부터", "보다", "처럼", "라고",
    "에는", "에도", "이나", "거나", "은", "는", "이", "가", "을", "를", "의", "에", "와",
    "과", "도", "로", "만", "랑",
)


def strip_particle(t: str) -> str:
    for p in PARTICLES:
        if len(t) > len(p) + 1 and t.endswith(p):
            return t[: -len(p)]
    return t


def tokens(s: str) -> list[str]:
    out = []
    for raw in re.split(r"[^0-9A-Za-z가-힣]+", s):
        t = raw.strip()
        if len(t) < 2:
            continue
        t = strip_particle(t)
        if len(t) < 2 or t in STOP:
            continue
        if re.fullmatch(r"[0-9]+", t):
            continue
        # 서술어(한다·된다·있다·아니라 …)는 절을 가리키는 열쇠말이 아니다
        if len(t) >= 2 and t.endswith("다"):
            continue
        out.append(t)
    return out


def pick_blocks(body: str, max_p=3, max_tbl=2, max_fig=1, p_chars=900) -> list[str]:
    """본문에서 모달에 보여 줄 핵심 블록만 고른다 (문서 순서 유지)."""
    parts: list[str] = []
    p_count = tbl_count = fig_count = 0

    # 후보: 문단 / 표(캡션 포함) / 그림
    pattern = re.compile(
        r'(<div class="tbl-cap">.*?</div>\s*<div class="tbl-scroll">.*?</div>)'
        r"|(<figure class=\"fig\">.*?</figure>)"
        r"|(<p>.*?</p>)",
        re.S,
    )
    for m in pattern.finditer(body):
        block = m.group(1) or m.group(2) or m.group(3)
        if not block:
            continue
        if block.startswith('<div class="tbl-cap"'):
            if tbl_count >= max_tbl:
                continue
            tbl_count += 1
            parts.append(block)
        elif block.startswith("<figure"):
            if fig_count >= max_fig:
                continue
            if len(block) > 6000:      # 큰 도해는 모달에서 잘린다 — 캡션만 남긴다
                cap = re.search(r"<figcaption>(.*?)</figcaption>", block, re.S)
                if cap:
                    parts.append("<figure class=\"fig fig--cap\"><figcaption>%s</figcaption></figure>" % cap.group(1))
                    fig_count += 1
                continue
            fig_count += 1
            parts.append(block)
        else:
            if p_count >= max_p:
                continue
            # 긴 문단은 문장 경계에서 자른다
            if len(block) > p_chars:
                cut = block[:p_chars]
                cut = cut[: cut.rfind(".") + 1] if "." in cut[100:] else cut
            else:
                cut = block
            p_count += 1
            parts.append(cut)

    return parts


def build() -> dict:
    src = SRC.read_text(encoding="utf-8")
    rounds = []
    for rm in ROUND_RE.finditer(src):
        round_id = rm.group(1)
        # 이 회차 패널의 끝: 다음 round-panel 시작 또는 </main>
        tail = src[rm.end():]
        nxt = ROUND_RE.search(tail)
        panel = tail[: nxt.start()] if nxt else tail
        # 회차 제목 (h1)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", panel, re.S)
        label = text_of(h1.group(1))[:120] if h1 else round_id
        sections = []
        for sm in SEC_RE.finditer(panel):
            sec_id = sm.group(1)
            body = sm.group(2)
            hm = H2_RE.search(body)
            if not hm:
                continue
            head = hm.group(1)
            snm = SN_RE.search(head)
            if not snm:
                continue
            num = snm.group(1)
            title = text_of(SN_RE.sub("", head))
            if not title:
                continue
            # 키워드: 제목 토큰 + 본문 상위 토큰 + NFTC/NFP 코드
            kw: list[str] = []
            for t in tokens(title):
                if t not in kw:
                    kw.append(t)
            for code in re.findall(r"(?:NFTC|NFPC)\s*[0-9]{3}[A-Z]?", text_of(body)):
                c = code.replace(" ", "")
                if c not in kw:
                    kw.append(c)
            freq: dict[str, int] = {}
            for t in tokens(text_of(body)):
                freq[t] = freq.get(t, 0) + 1
            extra = sorted(
                (k for k, v in freq.items() if v >= 2 and len(k) >= 2),
                key=lambda k: (-freq[k], -len(k)),
            )
            for t in extra[:14]:
                if t not in kw:
                    kw.append(t)
            sections.append(
                {
                    "round": round_id,
                    "num": num,
                    "id": sec_id,
                    "title": title,
                    "keywords": kw[:28],
                    "html": "".join(pick_blocks(body)),
                }
            )
        if sections:
            rounds.append({"round": round_id, "label": label, "sections": sections})

    flat = [s for r in rounds for s in r["sections"]]
    return {
        "schema": "fire-quiz/study-sections@1",
        "source": "study.html",
        "generated": __import__("datetime").datetime.now(
            __import__("datetime").timezone(__import__("datetime").timedelta(hours=9))
        ).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "count": len(flat),
        "rounds": rounds,
    }


def main(argv: list[str]) -> int:
    data = build()
    if not data["count"]:
        print("절을 하나도 찾지 못했습니다 — study.html 형식을 확인하세요", file=sys.stderr)
        return 1
    if "--check" in argv:
        for r in data["rounds"]:
            print(f"{r['round']} · 절 {len(r['sections'])}개 · {r['label'][:50]}")
        total = len(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        print(f"전체 {data['count']}절 · {total/1024:.0f} KB (쓰지 않음)")
        return 0
    DST.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total = DST.stat().st_size
    print(f"저장 {DST.relative_to(ROOT)} · {data['count']}절 · {total/1024:.0f} KB")
    for r in data["rounds"]:
        print(f"  {r['round']} · {len(r['sections'])}절")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
