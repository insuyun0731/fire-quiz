#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-12 교안의 5차 규격 위반(문단 5줄 초과·한 절 강조 3~6개)을 고친다.

    python3 tools/fix_p5_1212.py study.html ../tmp-1212-install/drafts/morning/study-2026-12-12.final.html

- 문단: 보이는 글자 178자 이하가 되도록 문장 경계에서 나눈다.
  굵게(<b>) 같은 인라인 태그 안에서는 나누지 않는다(태그가 문단 사이로 쪼개지면 안 된다).
- 강조: 절마다 hl-num·hl-exc·hl-trap 각 1개 이상을 남기고 합계 6개 이하로 줄인다.
  그 색이 가장 많이 남은 것의 마지막 항목부터 <b>로 되돌린다(앞쪽이 대표 문장).
- 태그가 문단 사이로 끊긴 자국이 있으면 두 문단을 다시 붙여 규칙대로 다시 나눈다(수선).
- 2026-12-12 회차 구간만 건드린다. 이미 규격을 지키는 문단·절은 그대로 둔다(멱등).
"""
from __future__ import annotations

import re
import sys

LIMIT = 178
HL = ("hl-num", "hl-exc", "hl-trap")
SEC = re.compile(r'(<section class="ch-sec" id="(s[0-9]+)">)(.*?)(</section>)', re.S)
PARA = re.compile(r'(<p(?:\s[^>]*)?>)(.*?)(</p>)', re.S)
SKIP = re.compile(r"foot-note|tbl-tip|tbl-cap")
VOID = {"br", "hr", "img", "input", "meta", "link"}


def visible_len(html: str) -> int:
    return len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip())


def sentences(text: str) -> list[str]:
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in ".!?…":
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return out


def split_inner(inner: str, limit: int = LIMIT, allow_hl: bool = False) -> list[str]:
    """인라인 태그 안에서는 나누지 않되, 굵게 같은 무해한 태그는 닫았다가 다음 문단 첫머리에서
    다시 열어 서식을 잇는다(hl-* 강조 태그는 나누지 않는다)."""
    tokens = [t for t in re.split(r"(<[^>]+>)", inner) if t]
    parts, cur, cur_len, stack = [], [], 0, []
    for tok in tokens:
        if tok.startswith("<"):
            m = re.match(r"</\s*(\w+)", tok)
            if m:
                if stack and stack[-1][0] == m.group(1).lower():
                    stack.pop()
            else:
                m2 = re.match(r"<\s*(\w+)", tok)
                if m2 and m2.group(1).lower() not in VOID and not tok.rstrip().endswith("/>"):
                    stack.append((m2.group(1).lower(), tok, "hl-" in tok))
            cur.append(tok)
            continue
        for sent in sentences(tok):
            s = sent.strip()
            if not s:
                cur.append(sent)
                continue
            if cur_len and cur_len + len(s) > limit and (allow_hl or not any(h for _, _, h in stack)):
                closes = "".join("</%s>" % n for n, _, _ in reversed(stack))
                reopens = "".join(t for _, t, _ in stack)
                parts.append("".join(cur) + closes)
                cur, cur_len = ([reopens] if reopens else []), 0
            cur.append((" " if cur_len else "") + s)
            cur_len += len(s) + (1 if cur_len else 0)
        if tok and tok[-1].isspace():
            cur.append(" ")
    if cur:
        parts.append("".join(cur))
    if len(parts) > 1 and visible_len(parts[-1]) < 20:
        tail = parts.pop()
        parts[-1] = parts[-1].rstrip() + " " + tail.strip()
    return [p.strip() for p in parts if p.strip()]


def unbalanced(inner: str) -> bool:
    for tag in ("b", "span", "sub", "sup", "strong", "em"):
        if len(re.findall(r"<%s[\s>]" % tag, inner)) != len(re.findall(r"</%s>" % tag, inner)):
            return True
    return False


def fix_paragraphs(body: str) -> tuple[str, int]:
    changed = 0

    def repl(m):
        nonlocal changed
        attr, inner = m.group(1), m.group(2)
        if SKIP.search(attr) or re.search(r"<(br|table|figure|svg|ul|ol|div)\b", inner, re.I):
            return m.group(0)
        if visible_len(inner) <= LIMIT:
            return m.group(0)
        parts = split_inner(inner)
        if len(parts) < 2 or any(visible_len(x) > LIMIT for x in parts):
            forced = split_inner(inner, allow_hl=True)
            if len(forced) > len(parts) or any(visible_len(x) > LIMIT for x in parts):
                parts = forced
        changed += 1
        return "".join("%s%s</p>" % (attr, p) for p in parts)

    return PARA.sub(repl, body), changed


def repair(body: str) -> tuple[str, int]:
    """태그가 쪼개진 인접 문단을 붙여 다시 나눈다."""
    joined = 0
    while True:
        ms = list(PARA.finditer(body))
        target = None
        for a, b in zip(ms, ms[1:]):
            if a.group(1) != b.group(1):
                continue
            if unbalanced(a.group(2)) and body[a.end():b.start()].strip() == "":
                target = (a, b)
                break
        if not target:
            return body, joined
        a, b = target
        inner = a.group(2).rstrip() + " " + b.group(2).lstrip()
        parts = split_inner(inner)
        new = "".join("%s%s</p>" % (a.group(1), p) for p in parts)
        body = body[:a.start()] + new + body[b.end():]
        joined += 1


def fix_highlights(body: str) -> str:
    while True:
        counts = {k: len(re.findall(r"\b" + k + r"\b", body)) for k in HL}
        if sum(counts.values()) <= 6:
            return body
        cand = [k for k in HL if counts[k] >= 2]
        if not cand:
            return body
        kind = max(cand, key=lambda k: (counts[k], -HL.index(k)))
        last = None
        for last in re.finditer(r'class="([^"]*)\b' + kind + r'\b([^"]*)"', body):
            pass
        if last is None:
            return body
        cls = (last.group(1) + last.group(2)).replace("  ", " ").strip()
        body = body[:last.start()] + (('class="%s"' % cls) if cls else "") + body[last.end():]


def fix_file(path: str) -> None:
    s = open(path, encoding="utf-8").read()
    start = s.index('<section class="round-panel" data-round-id="2026-12-12"')
    nxt = re.search(r'<section class="round-panel"(?![^>]*2026-12-12)', s[start + 10:])
    end = start + 10 + nxt.start() if nxt else len(s)
    region = s[start:end]
    out, pos, np_, nr = [], 0, 0, 0
    for m in SEC.finditer(region):
        out.append(region[pos:m.start()])
        body, c = fix_paragraphs(m.group(3))
        np_ += c
        body, j = repair(body)
        nr += j
        body = fix_highlights(body)
        out.append(m.group(1) + body + m.group(4))
        pos = m.end()
    out.append(region[pos:])
    region2 = "".join(out)
    open(path, "w", encoding="utf-8").write(s[:start] + region2 + s[end:])
    counts = [(m.group(2), sum(len(re.findall(r"\b" + k + r"\b", m.group(3))) for k in HL))
              for m in SEC.finditer(region2)]
    bad = [(m.group(2), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(3))).strip()[:30])
           for m in PARA.finditer(region2) if unbalanced(m.group(2))]
    print(f"{path}: 문단 {np_}개 분리 · 수선 {nr} · 강조 {counts} · 깨진 문단 {len(bad)}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fix_file(p)
