#!/usr/bin/env python3
"""화 Q15 빈칸 채점 로컬 검증 — 공개 index.html 의 실제 채점 함수를 그대로 떼어
quickjs 로 실행한다. 브라우저·네트워크·서버 제출이 전혀 없다.

검증 대상(공개 소스의 실제 함수): normalize·hasHangul·blankLoose·stripBlankSuffix·
blankAnswerPool·numberKey·isBlankAnswer, 그리고 index.html 의 QUESTIONS 배열.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "index.html"

FUNCS = [
    "normalize",
    "hasHangul",
    "blankLoose",
    "stripBlankSuffix",
    "blankAnswerPool",
    "numberKey",
    "isBlankAnswer",
]
CONSTS = ["BLANK_SUFFIXES"]


def grab(src: str, header: str) -> str:
    """header(예: 'function blankLoose' 또는 'const BLANK_SUFFIXES')부터 짝이 맞는 끝까지."""
    i = src.index(header)
    # 첫 '{' 뒤부터 중괄호/대괄호 균형으로 끝을 찾는다(문자열·주석은 이 블록들에 없다).
    j = src.index("{", i) if "{" in src[i:i + 300] else i
    depth = 0
    for k in range(j, len(src)):
        c = src[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1] + (";" if header.startswith("const") else "")
    raise ValueError(header)


def array_block(src: str, header: str) -> str:
    i = src.index(header)
    j = src.index("[", i)
    depth = 0
    in_str = False
    esc = False
    for k in range(j, len(src)):
        c = src[k]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return src[i:k + 2]
    raise ValueError(header)


def main() -> int:
    src = SRC.read_text(encoding="utf-8")

    parts = [array_block(src, "var QUESTIONS = [")]
    for c in CONSTS:
        parts.append(grab(src, f"const {c} ="))
    for f in FUNCS:
        parts.append(grab(src, f"function {f}("))

    js = "\n".join(parts) + """
    const __q15 = QUESTIONS.find(q => q.id === 15);
    const cases = [
      ["1000", true], ["1,000", true], ["1000 ㎡", true], ["1,000 ㎡", true],
      ["1000㎡", true], ["1", false], ["000", false], ["000 ㎡", false],
      ["1200", false], ["600", false], ["", false]
    ];
    return JSON.stringify({
      type: __q15.type,
      pool: blankAnswerPool(__q15),
      results: cases.map(([v, want]) => ({ v, want, got: isBlankAnswer(__q15, v) })),
      sample: {
        q14_600: isBlankAnswer(QUESTIONS.find(q => q.id === 14), "600"),
        q14_60: isBlankAnswer(QUESTIONS.find(q => q.id === 14), "60"),
        q17_45: isBlankAnswer(QUESTIONS.find(q => q.id === 17), "45")
      }
    }, null, 1);
    """

    ctx = quickjs.Context()
    out = ctx.eval("(function(){ " + js + " })()")
    print(out)

    import json

    data = json.loads(out)
    print(f"\n화 Q15 type={data['type']} / 인정 배열={data['pool']}")
    fails = 0
    for r in data["results"]:
        ok = r["got"] is r["want"]
        fails += 0 if ok else 1
        print(f"  [{'OK ' if ok else 'FAIL'}] '{r['v']}' → {'정답' if r['got'] else '오답'}"
              f" (기대 {'정답' if r['want'] else '오답'})")
    print(f"\n표본(다른 숫자 빈칸): 화 Q14 '600'={data['sample']['q14_600']}, "
          f"Q14 '60'={data['sample']['q14_60']}, Q17 '45'={data['sample']['q17_45']}")
    print("RESULT:", "PASS" if fails == 0 else f"FAIL({fails})")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
