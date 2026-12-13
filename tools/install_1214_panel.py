#!/usr/bin/env python3
"""2026-12-14 화재조기진압용 스프링클러설비(NFTC 103B) 회차 패널을 study.html 에 '한 번만' 설치한다.

- 정본 HTML(study-2026-12-14.final.html)의 round-panel 블록을 떼어 study.html 의 2026-12-13 패널 앞에 넣는다.
- 이 패널의 #inspectionReportMount / #fx-inspection-data 는 data-inspection-mount + 회차별 id(#fx-inspection-data-1214)로 바꿔 중복 id 를 만들지 않는다.
- ROUNDS 배열 맨 앞에 2026-12-14 추가(lectures 18). 이미 설치되어 있으면 아무 것도 하지 않는다(멱등).
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    os.path.join(os.path.dirname(ROOT), "tmp-1214-install", "drafts", "morning", "study-2026-12-14.final.html"),
    os.path.join(os.path.dirname(ROOT), "tmp-1214-final", "drafts", "morning", "study-2026-12-14.final.html"),
    os.path.expanduser("~/work/fire-study-private/drafts/morning/study-2026-12-14.final.html"),
    os.path.join(os.path.dirname(ROOT), "fire-study-private", "drafts", "morning", "study-2026-12-14.final.html"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
if not SRC: sys.exit("source not found")
DST = os.path.join(ROOT, "study.html")
src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()
if 'data-round-id="2026-12-14"' in dst:
    print("already installed"); sys.exit(0)

start = src.index('<section class="round-panel" data-round-id="2026-12-14">')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]
block = block.replace('<section class="round-panel" data-round-id="2026-12-14">',
                      '<section class="round-panel" data-round-id="2026-12-14" data-round="2026-12-14" data-std="NFTC 103B" data-chip-title="화재조기진압용(103B)">', 1)

mount = '\n    <div id="inspectionReportMount"></div>\n'
assert mount in block, "mount not found in panel"
block = block.replace(mount, '\n    <div data-inspection-mount data-inspection-src="#fx-inspection-data-1214"></div>\n', 1)
data_tag = '<script type="application/json" id="fx-inspection-data">'
assert data_tag in block
block = block.replace(data_tag, '<script type="application/json" id="fx-inspection-data-1214">', 1)

anchor = dst.index("2026-12-13 · 제17장")
pos = dst.rfind("<!--", 0, anchor)
assert pos != -1
comment = ("    <!-- ══════════════════════════════════════════════════════════\n"
           "         2026-12-14 · 제18장 · 화재조기진압용 스프링클러설비(NFTC 103B)\n"
           "         ══════════════════════════════════════════════════════════ -->\n")
dst = dst[:pos] + comment + block + "\n\n" + dst[pos:]

old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-13",'
new_rounds = ('    const ROUNDS = [\n      {\n        id: "2026-12-14",\n        label: "2026-12-14",\n'
              '        created: "2026-12-14",\n        order: 1,\n        lectures: 18\n      },\n'
              '      {\n        id: "2026-12-13",')
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)
open(DST, "w", encoding="utf-8").write(dst)
print("installed; study.html bytes:", len(dst.encode("utf-8")), "panel bytes:", len(block.encode("utf-8")), "src:", SRC)
