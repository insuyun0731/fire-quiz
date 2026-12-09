#!/usr/bin/env python3
"""12-09 13:00 ChatGPT 변경분 확인 지적 6건 정정 (2026-12-09 16:xx KST)

대상: index.html · pe.html · archives/{index,pe}/2026-12-09-pm.json
      fire-study-private/drafts/lunch/quiz-2026-12-09.md

치환은 문자열 단위로 하고, 파일마다 기대 개수를 확인한다. 하나라도 어긋나면
아무 파일도 쓰지 않고 실패한다(부분 반영 방지).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent               # work/fire-quiz
PRIV = ROOT.parent / "fire-study-private"
DRAFT = PRIV / "drafts" / "lunch" / "quiz-2026-12-09.md"

FILES = {
    "index": ROOT / "index.html",
    "index_arch": ROOT / "archives" / "index" / "2026-12-09-pm.json",
    "pe": ROOT / "pe.html",
    "pe_arch": ROOT / "archives" / "pe" / "2026-12-09-pm.json",
    "draft": DRAFT,
}

# ── 1. 화 Q15 — 쉼표 분할로 깨진 인정 배열 ──────────────────
Q15_OLD_HTML = (
    '                "answers": [\n'
    '            "1000",\n'
    '            "1",\n'
    '            "000 ㎡",\n'
    '            "1",\n'
    '            "000",\n'
    '            "1000 ㎡"\n'
    '      ],'
)
Q15_NEW_HTML = (
    '                "answers": [\n'
    '            "1000",\n'
    '            "1,000",\n'
    '            "1000 ㎡",\n'
    '            "1,000 ㎡"\n'
    '      ],'
)
Q15_OLD_JSON = '"answers":["1000","1","000 ㎡","1","000","1000 ㎡"]'
Q15_NEW_JSON = '"answers":["1000","1,000","1000 ㎡","1,000 ㎡"]'

# ── 2. 기 Q25 음향장치 — '보장' 제거, 성능(2.5.1.4.2)·배치(2.5.1.3) 구분 ──
Q25_CHOICE_OLD = (
    "제품의 성능을 같은 조건에서 비교하기 위한 기준 거리에서의 음압 조건이며, "
    "실제 각 지점의 음량은 배치로 따로 보장한다"
)
Q25_CHOICE_NEW = (
    "제품의 성능을 같은 조건에서 비교하기 위한 기준 거리에서의 음압 조건이며, "
    "실제 각 지점의 가청은 층별 배치와 유효 경보로 따로 정하고 거리만으로 보장되지는 않는다"
)
Q25_EXPLAIN_OLD = (
    "실제 공간에서 그 소리가 각 지점에 충분히 도달하는지는 층마다 지구음향장치를 두고 "
    "수평거리를 25 m 이하로 묶어 보장한다. 두 조건이 서로를 대신하지 않는다."
)
Q25_EXPLAIN_NEW = (
    "실제 공간에서 그 소리가 각 지점에 충분히 들리는지는 층마다 지구음향장치를 두고 "
    "수평거리를 25 m 이하로 묶는 별도 요건(2.5.1.3)이 정한다. 거리만으로 음량이 보장되지 않는다. "
    "벽·적치물·배경 소음이 사이에 남기 때문이다. 두 조건이 서로를 대신하지 않는다."
)
Q25_NOTE_OLD = "각 지점의 음량은 배치(수평거리 25 m 이하)로 보장합니다."
Q25_NOTE_NEW = (
    "각 지점의 음량은 층별 배치에서 수평거리 25 m 이하와 유효 경보를 요구하는 별도 요건으로 정하며, "
    "거리만으로 보장되지는 않습니다."
)
Q25_DEFAULT_OLD = (
    "90 dB는 1 m에서의 제품 성능 조건이고, 실제 도달은 층별 배치와 25 m 수평거리로 보장합니다."
)
Q25_DEFAULT_NEW = (
    "90 dB는 1 m에서의 제품 성능 조건이고, 실제 각 지점의 가청은 층별 배치에서 수평거리 25 m 이하와 "
    "유효 경보를 요구하는 별도 요건으로 정합니다. 거리만으로 음량이 보장되지는 않습니다."
)
Q25_REF_OLD = "음향장치의 90 dB · 그 값이 보증하는 범위 · AI 예상"
Q25_REF_NEW = "음향장치의 90 dB · 그 값이 재는 것 · AI 예상"

# ── 3. 기 Q27 — 전기저장장치(여섯 글자) ────────────────────
Q27_OLD = "(일곱 글자)"
Q27_NEW = "(여섯 글자)"

# ── 4. 기 Q13 — 단서 특정 + 일시적 열·연기·먼지 전제를 세 유형에 공통 ──
Q13_PROMPT_OLD = (
    "지하층·무창층 등으로서 환기가 잘되지 않거나 실내면적이 40 ㎡ 미만인 장소, 또는 "
    "감지기의 부착면과 실내 바닥과의 거리가 2.3 m 이하이면서 일시적인 열·연기·먼지로 "
    "화재신호를 낼 우려가 있는 장소에, 그 장소에 적응성 있는 감지기를 설치했다면 "
    "그 장소에는 축적기능이 있는 수신기를 따로 설치하지 않아도 된다."
)
Q13_PROMPT_NEW = (
    "지하층·무창층 등으로서 환기가 잘되지 않거나 실내면적이 40 ㎡ 미만인 장소와, "
    "감지기의 부착면과 실내 바닥과의 거리가 2.3 m 이하인 장소는 일시적인 열·연기·먼지로 "
    "화재신호를 낼 우려가 있는 장소다. 이런 장소에 비화재보 우려 장소에 대한 단서에 따라 "
    "선정한 감지기를 설치했다면, 그 장소에는 축적기능이 있는 수신기를 따로 설치하지 않아도 된다."
)
Q13_EXPLAIN_OLD = (
    "축적기능 수신기를 요구하는 조항은 위 세 조건(환기 불량 지하층·무창층, 실내면적 40 ㎡ 미만, "
    "부착면과 바닥 2.3 m 이하이면서 일시적 열·연기·먼지 우려)을 정하고, "
    '단서로 \\"비화재보 우려 장소에 적응성 있는 감지기를 설치한 경우에는 그렇지 않다\\"고 붙인다. '
    "지문은 이 단서를 그대로 담았다."
)
Q13_EXPLAIN_NEW = (
    "축적기능 수신기를 요구하는 조항은 위 세 조건(환기 불량 지하층·무창층, 실내면적 40 ㎡ 미만, "
    "부착면과 바닥 2.3 m 이하)을 비화재보 우려 장소로 묶고, 단서로 "
    '\\"비화재보 우려 장소에 대한 단서에 따라 선정한 감지기를 설치한 경우에는 그렇지 않다\\"고 붙인다. '
    "지문은 이 단서를 그대로 담았다."
)

# ── 5. 기 Q23 — 기본 힌트의 'R형=감지기 단위' → 고유신호 수신 ──
Q23_DEFAULT_OLD = (
    "P형은 공통신호(회선 단위), R형은 고유신호(감지기 단위) 방식이며, "
    "두 방식 모두 직접 또는 중계기를 통해 신호를 받을 수 있습니다."
)
Q23_DEFAULT_NEW = (
    "P형은 공통신호(회선 단위), R형은 고유신호 방식이며, 두 방식 모두 직접 또는 중계기를 통해 "
    "신호를 받을 수 있습니다. R형에서 감지기별 식별은 주소형 구성에서 가능합니다."
)

# ── 6. 기 Q30 — '최소' 명시 ────────────────────────────────
Q30_OLD = "방호구역 1 ㎥당 소화약제량으로 옳은 것은?"
Q30_NEW = "방호구역 1 ㎥당 최소 소화약제량으로 옳은 것은?"

# 초안 화 Q15 표기 메모
DRAFT_Q15_OLD = "- **정답**: `1000` / 인정 `1,000 ㎡`, `1,000`, `1000 ㎡`"
DRAFT_Q15_NEW = (
    "- **정답**: `1000` / 인정 `1,000 ㎡`, `1,000`, `1000 ㎡` "
    "(천 단위 쉼표는 한 문자열로 유지 — 쉼표로 나누면 `1`·`000`이 정답이 된다)"
)

PE_PAIRS = [
    (Q25_CHOICE_OLD, Q25_CHOICE_NEW, 2),      # 보기 + ex-answer
    (Q25_EXPLAIN_OLD, Q25_EXPLAIN_NEW, 1),
    (Q25_NOTE_OLD, Q25_NOTE_NEW, 2),          # optionNotes[0] + wrongHints ①
    (Q25_DEFAULT_OLD, Q25_DEFAULT_NEW, 1),
    (Q25_REF_OLD, Q25_REF_NEW, 1),
    (Q27_OLD, Q27_NEW, 1),
    (Q13_PROMPT_OLD, Q13_PROMPT_NEW, 1),
    (Q13_EXPLAIN_OLD, Q13_EXPLAIN_NEW, 1),
    (Q23_DEFAULT_OLD, Q23_DEFAULT_NEW, 1),
    (Q30_OLD, Q30_NEW, 1),
]

# 파일별 계획을 먼저 메모리에 적용하고, 전부 성공했을 때만 쓴다.
PLAN = {
    "index": [(Q15_OLD_HTML, Q15_NEW_HTML, 1)],
    "index_arch": [(Q15_OLD_JSON, Q15_NEW_JSON, 1)],
    "pe": list(PE_PAIRS),
    "pe_arch": list(PE_PAIRS),
    # 초안 본문은 따옴표를 이스케이프하지 않으므로 Q13 해설만 초안용 짝을 쓴다.
    "draft": [(Q25_CHOICE_OLD, Q25_CHOICE_NEW, 1)]
    + [p for p in PE_PAIRS if p[0] not in (Q25_CHOICE_OLD, Q13_EXPLAIN_OLD)]
    + [
        (
            Q13_EXPLAIN_OLD.replace('\\"', '"'),
            Q13_EXPLAIN_NEW.replace('\\"', '"'),
            1,
        ),
        (DRAFT_Q15_OLD, DRAFT_Q15_NEW, 1),
    ],
}


def main():
    staged = {}
    for key, pairs in PLAN.items():
        path = FILES[key]
        text = path.read_text(encoding="utf-8")
        orig = text
        for old, new, expect in pairs:
            n = text.count(old)
            if n != expect:
                raise SystemExit(f"[FAIL] {path.name}: 기대 {expect}건, 실제 {n}건 → {old[:50]!r}")
            text = text.replace(old, new)
        if text == orig:
            raise SystemExit(f"[FAIL] {path.name}: 변경 없음")
        staged[key] = text

    for key in ("index_arch", "pe_arch"):
        json.loads(staged[key])

    for key, text in staged.items():
        FILES[key].write_text(text, encoding="utf-8")
        print(f"  wrote {FILES[key].relative_to(ROOT.parent)}")
    print("OK — 6건 반영")


if __name__ == "__main__":
    main()
