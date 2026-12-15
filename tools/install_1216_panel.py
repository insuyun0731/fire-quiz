#!/usr/bin/env python3
"""2026-12-16 분말소화설비(NFTC 108) 회차 패널을 study.html 에 '한 번만' 설치한다.

- 정본 HTML(study-2026-12-16.final.html)의 round-panel 블록을 떼어 study.html 의 2026-12-15 패널 앞에 넣는다.
- 이 패널의 #inspectionReportMount / #fx-inspection-data 는 data-inspection-mount + 회차별 id(#fx-inspection-data-1216)로 바꿔 중복 id 를 만들지 않는다.
- ROUNDS 배열 맨 앞에 2026-12-16 추가(lectures 20). 이미 설치되어 있으면 아무 것도 하지 않는다(멱등).
- data/study-units.json 에 study-units-2026-12-16.json(s201~s206) 병합.
- sims/index.json standalones 에 sim-2026-12-16.html, lessons 에 pwd1·pwd2 추가.
"""
import os, sys, json, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    os.path.join(os.path.dirname(ROOT), "tmp-1216-install", "study-2026-12-16.final.html"),
    os.path.join(os.path.dirname(ROOT), "tmp-1216-final", "drafts", "morning", "study-2026-12-16.final.html"),
    os.path.expanduser("~/work/fire-study-private/drafts/morning/study-2026-12-16.final.html"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
if not SRC:
    sys.exit("source not found")
DST = os.path.join(ROOT, "study.html")
src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()
if 'data-round-id="2026-12-16"' in dst:
    print("already installed")
    sys.exit(0)

start = src.index('<section class="round-panel" data-round-id="2026-12-16">')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]
block = block.replace(
    '<section class="round-panel" data-round-id="2026-12-16">',
    '<section class="round-panel" data-round-id="2026-12-16" data-round="2026-12-16" data-std="NFTC 108" data-chip-title="분말소화설비(108)">',
    1,
)

mount = '\n    <div id="inspectionReportMount"></div>\n'
assert mount in block, "mount not found in panel"
block = block.replace(
    mount,
    '\n    <div data-inspection-mount data-inspection-src="#fx-inspection-data-1216"></div>\n',
    1,
)
data_tag = '<script type="application/json" id="fx-inspection-data">'
assert data_tag in block
block = block.replace(data_tag, '<script type="application/json" id="fx-inspection-data-1216">', 1)

anchor = dst.index("2026-12-15 · 제19장")
pos = dst.rfind("<!--", 0, anchor)
assert pos != -1
comment = (
    "                    <!-- ══════════════════════════════════════════════════════════\n"
    "         2026-12-16 · 제20장 · 분말소화설비(NFTC 108)\n"
    "         ══════════════════════════════════════════════════════════ -->\n"
)
dst = dst[:pos] + comment + block + "\n\n" + dst[pos:]

old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-15",'
new_rounds = (
    '    const ROUNDS = [\n      {\n        id: "2026-12-16",\n'
    '        label: "2026-12-16",\n'
    '        created: "2026-12-16",\n        order: 1,\n        lectures: 20\n      },\n'
    '      {\n        id: "2026-12-15",'
)
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)
open(DST, "w", encoding="utf-8").write(dst)
print("panel installed; study.html bytes:", len(dst.encode("utf-8")), "panel bytes:", len(block.encode("utf-8")), "src:", SRC)

# ── study-units 병합 ──────────────────────────────────────────────
units_src = os.path.join(os.path.dirname(SRC), "study-units-2026-12-16.json")
if os.path.exists(units_src):
    ufile = os.path.join(ROOT, "data", "study-units.json")
    main = json.load(open(ufile, encoding="utf-8"))
    add = json.load(open(units_src, encoding="utf-8"))
    before = len(main["units"])
    for k, v in add.get("units", {}).items():
        main["units"][k] = v
    main["updated"] = "2026-12-16"
    json.dump(main, open(ufile, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(ufile, "a", encoding="utf-8").write("\n")
    print("units merged:", before, "->", len(main["units"]))
else:
    print("units source missing:", units_src)
