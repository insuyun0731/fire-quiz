#!/usr/bin/env python3
"""2026-12-12 특별피난계단 계단실·부속실 제연설비(NFTC 501A) 회차 패널을 study.html 에 '한 번만' 설치한다.

- 정본 HTML(study-2026-12-12.final.html)의 round-panel 블록을 떼어 study.html 의 2026-12-11 패널 앞에 넣는다.
- 시뮬레이터 id 는 smk1·smk2 전용 접두사 — 기존 회차(hy·pw·cs·gas·adt·mist·foam)와 충돌 없음.
- 이 패널의 #inspectionReportMount / #fx-inspection-data 는 data-inspection-mount +
  회차별 id(#fx-inspection-data-1212)로 바꿔 중복 id 를 만들지 않는다(2026-12-11 패널은 그대로 둔다).
- ROUNDS 배열 맨 앞에 2026-12-12 추가.
이미 설치되어 있으면 아무 것도 하지 않는다(멱등).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    os.path.join(os.path.dirname(ROOT), "tmp-1212-install", "drafts", "morning",
                 "study-2026-12-12.final.html"),
    os.path.expanduser("~/work/fire-study-private/drafts/morning/study-2026-12-12.final.html"),
    os.path.join(os.path.dirname(ROOT), "fire-study-private", "drafts", "morning",
                 "study-2026-12-12.final.html"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
if not SRC:
    sys.exit("source not found")
DST = os.path.join(ROOT, "study.html")

src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()

if 'data-round-id="2026-12-12"' in dst:
    print("already installed")
    sys.exit(0)

# ── 0. 패널 블록 떼기
start = src.index('<section class="round-panel" data-round-id="2026-12-12">')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]

# ── 1. data-round 병기(계획서 검증 선택자 호환)
block = block.replace('<section class="round-panel" data-round-id="2026-12-12">',
                      '<section class="round-panel" data-round-id="2026-12-12" data-round="2026-12-12">', 1)

# ── 2. 검수표 마운트·데이터 id 를 이 회차 전용으로
mount = '\n    <div id="inspectionReportMount"></div>\n'
assert mount in block, "mount not found in panel"
block = block.replace(
    mount,
    '\n    <div data-inspection-mount data-inspection-src="#fx-inspection-data-1212"></div>\n', 1)
data_tag = '<script type="application/json" id="fx-inspection-data">'
assert data_tag in block, "inspection data tag not found in panel"
block = block.replace(data_tag,
                      '<script type="application/json" id="fx-inspection-data-1212">', 1)

# ── 3. study.html 삽입 위치: 2026-12-11 패널 주석 앞
anchor = dst.index("2026-12-11 · 제15장")
pos = dst.rfind("<!--", 0, anchor)
assert pos != -1, "insert marker not found"
comment = ("    <!-- ══════════════════════════════════════════════════════════\n"
           "         2026-12-12 · 제16장 · 특별피난계단의 계단실 및 부속실 제연설비(NFTC 501A)\n"
           "         ══════════════════════════════════════════════════════════ -->\n")
dst = dst[:pos] + comment + block + "\n\n" + dst[pos:]

# ── 4. ROUNDS 맨 앞에 추가
old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-11",'
new_rounds = ('    const ROUNDS = [\n'
              '      {\n        id: "2026-12-12",\n        label: "2026-12-12",\n'
              '        created: "2026-12-12",\n        order: 1,\n        lectures: 16\n      },\n'
              '      {\n        id: "2026-12-11",')
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)

open(DST, "w", encoding="utf-8").write(dst)
print("installed; study.html bytes:", len(dst.encode("utf-8")))
print("panel bytes:", len(block.encode("utf-8")))
