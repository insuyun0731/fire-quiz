#!/usr/bin/env python3
"""2026-12-11 연결송수관설비 회차 패널을 study.html 에 '한 번만' 설치한다.

- 정본 HTML(fire-study-private/drafts/morning/study-2026-12-11.final.html)의
  round-panel 블록을 떼어 study.html 의 2026-12-10 패널 앞에 넣는다.
- 시뮬레이터 id 는 이미 cs1~cs3 전용 접두사 — 기존 회차(hy·pw·gas·adt·mist·foam)와 충돌 없음.
- 2026-12-10 패널의 #inspectionReportMount / #fx-inspection-data 는
  data-inspection-mount + 회차별 id(#fx-inspection-data-1210)로 바꿔 중복 id 를 없앤다.
- ROUNDS 배열 맨 앞에 2026-12-11 추가.
이미 설치되어 있으면 아무 것도 하지 않는다(멱등).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser(
    "~/work/fire-study-private/drafts/morning/study-2026-12-11.final.html")
if not os.path.exists(SRC):
    SRC = os.path.join(os.path.dirname(ROOT), "fire-study-private", "drafts", "morning",
                       "study-2026-12-11.final.html")
DST = os.path.join(ROOT, "study.html")

src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()

if 'data-round-id="2026-12-11"' in dst:
    print("already installed")
    sys.exit(0)

# ── 0. 패널 블록 떼기
start = src.index('<section class="round-panel" data-round-id="2026-12-11">')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]

# ── 1. data-round 병기(계획서 검증 선택자 호환)
block = block.replace('<section class="round-panel" data-round-id="2026-12-11">',
                      '<section class="round-panel" data-round-id="2026-12-11" data-round="2026-12-11">', 1)

# ── 2. 기존 2026-12-10 패널의 검수표 마운트·데이터 id 를 회차별로 분리
i1210 = dst.index('<section class="round-panel" data-round-id="2026-12-10"')
mount = '\n    <div id="inspectionReportMount"></div>\n'
j = dst.index(mount, i1210)
dst = (dst[:j]
       + '\n    <div data-inspection-mount data-inspection-src="#fx-inspection-data-1210"></div>\n'
       + dst[j + len(mount):])
data_tag = '<script type="application/json" id="fx-inspection-data">'
k = dst.index(data_tag, i1210)
dst = dst[:k] + '<script type="application/json" id="fx-inspection-data-1210">' + dst[k + len(data_tag):]

# ── 3. study.html 삽입 위치: 2026-12-10 패널 주석 앞
marker = ("    <!-- ══════════════════════════════════════════════════════════\n"
          "         2026-12-10 · 제14장")
assert marker in dst, "insert marker not found"
comment = ("    <!-- ══════════════════════════════════════════════════════════\n"
           "         2026-12-11 · 제15장 · 연결송수관설비(NFTC 502)\n"
           "         ══════════════════════════════════════════════════════════ -->\n")
dst = dst.replace(marker, comment + block + "\n\n" + marker, 1)

# ── 4. ROUNDS 맨 앞에 추가
old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-10",'
new_rounds = ('    const ROUNDS = [\n'
              '      {\n        id: "2026-12-11",\n        label: "2026-12-11",\n'
              '        created: "2026-12-11",\n        order: 1,\n        lectures: 15\n      },\n'
              '      {\n        id: "2026-12-10",')
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)

open(DST, "w", encoding="utf-8").write(dst)
print("installed; study.html bytes:", len(dst.encode("utf-8")))
print("panel bytes:", len(block.encode("utf-8")))
