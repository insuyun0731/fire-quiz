#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""radio.html 각 마당(.part)에 [▶ 여기부터 듣기] 점프 버튼을 넣는다.

- 시각은 그 회차 MP3 길이(머리말 '30분 34초' 표기)를 마당 본문 글자 수 비율로 나눈
  **추정값**이다(도입부 4 % 가정). 대본이 본문 순서대로 읽히므로 마당 시작 지점을
  찾는 용도로는 충분하고, 버튼에는 '≈' 대신 '약' 표기로 추정임을 밝힌다.
- 여러 번 돌려도 중복되지 않는다(먼저 넣은 버튼은 같은 자리에서 교체).
"""
import re, os, html

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "radio.html")
s = open(P, encoding="utf-8").read()

EP_RE = re.compile(r'(<section class="ep" id="ep-[^"]+" data-ep="([^"]+)")(.*?)(?=<section class="ep" |</main>|<footer)', re.S)
PART_RE = re.compile(
    r'(<div class="part">\s*<div class="part-head">)(.*?)(</div>)(\s*<p class="part-body">)(.*?)(</p>)', re.S)
META_RE = re.compile(r'<span class="meta-pill">(\d+)분(?:\s*(\d+)초)?</span>')


def clock(sec):
    sec = max(0, int(round(sec)))
    return "%d:%02d" % (sec // 60, sec % 60)


def clean(t):
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", "", html.unescape(t))


made = 0
out = []
last = 0
for m in EP_RE.finditer(s):
    head_open, date, body = m.group(1), m.group(2), m.group(3)
    meta = META_RE.search(body)
    parts = list(PART_RE.finditer(body))
    if not meta or not parts:
        continue
    dur = int(meta.group(1)) * 60 + int(meta.group(2) or 0)
    lens = [max(1, len(clean(p.group(5)))) for p in parts]
    total = sum(lens)
    lead, span = dur * 0.04, dur * 0.94

    pieces, cursor = [], 0
    before = 0
    for p, L in zip(parts, lens):
        t = lead + span * (before / total)
        before += L
        btn = ('<button type="button" class="ep-jump" data-seek="%d" data-seek-ep="%s" '
               'title="이 마당부터 듣기 — 약 %s 지점(추정)">▶ <span class="lbl">여기부터</span><b>%s</b></button>'
               % (int(t), date, clock(t), clock(t)))
        phead = p.group(2)
        phead = re.sub(r'<button type="button" class="ep-jump".*?</button>', "", phead, flags=re.S).rstrip()
        newpart = p.group(1) + phead + btn + p.group(3) + p.group(4) + p.group(5) + p.group(6)
        pieces.append(body[cursor:p.start()])
        pieces.append(newpart)
        cursor = p.end()
        made += 1
    pieces.append(body[cursor:])
    out.append(s[last:m.start(3)])
    out.append("".join(pieces))
    last = m.end(3)

out.append(s[last:])
open(P, "w", encoding="utf-8").write("".join(out))
print("jump buttons:", made)
