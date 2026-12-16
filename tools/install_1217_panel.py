#!/usr/bin/env python3
"""2026-12-17 간이·화재조기진압용(ESFR) 스프링클러설비(NFTC 103A·103B) 회차 패널을
study.html 에 '한 번만' 설치한다.

- 정본 HTML(study-2026-12-17.final.html)의 round-panel 블록을 떼어 study.html 의
  2026-12-16 패널 앞에 넣는다.
- #inspectionReportMount / #fx-inspection-data 는 data-inspection-mount +
  회차별 id(#fx-inspection-data-1217)로 바꿔 중복 id 를 만들지 않는다.
- ROUNDS 배열 맨 앞에 2026-12-17 추가(lectures 21). 이미 있으면 아무 것도 하지 않는다(멱등).
- data/study-units.json 에 study-units-2026-12-17.json(s211~s216) 병합.

사용: python3 tools/install_1217_panel.py [--src <정본 html 경로>]
"""
import os, sys, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    os.environ.get("SRC_STUDY_1217", ""),
    "/workspace/work/d1217/study-2026-12-17.final.html",
    os.path.join(os.path.dirname(ROOT), "work", "d1217", "study-2026-12-17.final.html"),
]
SRC = next((p for p in CANDIDATES if p and os.path.exists(p)), None)
if not SRC:
    sys.exit("source not found")

DST = os.path.join(ROOT, "study.html")
src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()
if 'data-round-id="2026-12-17"' in dst:
    print("already installed")
    sys.exit(0)

start = src.index('<section class="round-panel" data-round-id="2026-12-17">')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]
block = block.replace(
    '<section class="round-panel" data-round-id="2026-12-17">',
    '<section class="round-panel" data-round-id="2026-12-17" data-round="2026-12-17"'
    ' data-std="NFTC 103A·103B" data-chip-title="간이·ESFR(103A·103B)">',
    1,
)

mount = '\n    <div id="inspectionReportMount"></div>\n'
assert mount in block, "mount not found in panel"
block = block.replace(
    mount,
    '\n    <div data-inspection-mount data-inspection-src="#fx-inspection-data-1217"></div>\n',
    1,
)
data_tag = '<script type="application/json" id="fx-inspection-data">'
assert data_tag in block
block = block.replace(data_tag, '<script type="application/json" id="fx-inspection-data-1217">', 1)

anchor = dst.index("2026-12-16 · 제20장")
pos = dst.rfind("<!--", 0, anchor)
assert pos != -1
line_start = dst.rfind("\n", 0, pos) + 1
indent = dst[line_start:pos]
comment = (
    indent + "<!-- ══════════════════════════════════════════════════════════\n"
    + indent + "         2026-12-17 · 제21장 · 간이·화재조기진압용(ESFR) 스프링클러설비(NFTC 103A·103B)\n"
    + indent + "         ══════════════════════════════════════════════════════════ -->\n"
)
dst = dst[:line_start] + comment + block + "\n\n" + dst[line_start:]

old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-16",'
new_rounds = (
    '    const ROUNDS = [\n      {\n        id: "2026-12-17",\n'
    '        label: "2026-12-17",\n'
    '        created: "2026-12-17",\n        order: 1,\n        lectures: 21\n      },\n'
    '      {\n        id: "2026-12-16",'
)
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)
open(DST, "w", encoding="utf-8").write(dst)
print("panel installed; study.html bytes:", len(dst.encode("utf-8")), "panel bytes:", len(block.encode("utf-8")), "src:", SRC)

# ── study-units 병합 ──────────────────────────────────────────────
units_src = os.path.join(os.path.dirname(SRC), "study-units-2026-12-17.json")
if os.path.exists(units_src):
    ufile = os.path.join(ROOT, "data", "study-units.json")
    main = json.load(open(ufile, encoding="utf-8"))
    add = json.load(open(units_src, encoding="utf-8"))
    before = len(main["units"])
    for k, v in add.get("units", {}).items():
        main["units"][k] = v
    main["updated"] = "2026-12-17"
    with open(ufile, "w", encoding="utf-8") as f:
        json.dump(main, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("units merged:", before, "->", len(main["units"]), "added:", sorted(add.get("units", {}).keys()))
else:
    print("units source missing:", units_src)
