#!/usr/bin/env python3
"""2026-12-18 제1장 「연소의 성질」 회차 패널을 study.html 에 설치한다 (멱등).

- 정본 HTML(study-2026-12-18.final.html)의 round-panel 블록을 떼어
  study.html 의 2026-12-17 패널 앞에 넣는다.
- 패널은 이미 data-inspection-mount + #fx-inspection-data-1218 구조다.
- ROUNDS 배열 맨 앞에 2026-12-18 추가(lectures 1 = 제1장).
- data/study-units.json 에 study-units-2026-12-18.json(s101~s106) 병합.
사용: python3 work/d1218/install_1218_panel.py
"""
import os, sys, json

ROOT = "/workspace/repos/fire-quiz"
SRC = "/workspace/work/d1218/priv/study-2026-12-18.final.html"
DST = os.path.join(ROOT, "study.html")

src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()
if 'data-round-id="2026-12-18"' in dst:
    print("already installed")
    sys.exit(0)

start = src.index('<section class="round-panel" data-round-id="2026-12-18"')
end = src.index("</main>", start)
block = src[start:end]
last = block.rindex("</section>") + len("</section>")
block = block[:last]
assert 'data-inspection-mount data-inspection-src="#fx-inspection-data-1218"' in block
assert 'id="fx-inspection-data-1218"' in block

anchor_txt = "2026-12-17 · 제21장"
anchor = dst.index(anchor_txt)
pos = dst.rfind("<!--", 0, anchor)
assert pos != -1
line_start = dst.rfind("\n", 0, pos) + 1
indent = dst[line_start:pos]
comment = (
    indent + "<!-- ══════════════════════════════════════════════════════════\n"
    + indent + "         2026-12-18 · 제1장 · 연소의 성질\n"
    + indent + "         ══════════════════════════════════════════════════════════ -->\n"
)
dst = dst[:line_start] + comment + block + "\n\n" + dst[line_start:]

old_rounds = '    const ROUNDS = [\n      {\n        id: "2026-12-17",'
new_rounds = (
    '    const ROUNDS = [\n      {\n        id: "2026-12-18",\n'
    '        label: "2026-12-18",\n'
    '        created: "2026-12-18",\n        order: 1,\n        lectures: 1\n      },\n'
    '      {\n        id: "2026-12-17",'
)
assert old_rounds in dst
dst = dst.replace(old_rounds, new_rounds, 1)
open(DST, "w", encoding="utf-8").write(dst)
print("panel installed; study.html bytes:", len(dst.encode("utf-8")), "panel bytes:", len(block.encode("utf-8")))

# ── study-units 병합 ──────────────────────────────────────────────
units_src = "/workspace/work/d1218/priv/study-units-2026-12-18.json"
ufile = os.path.join(ROOT, "data", "study-units.json")
main = json.load(open(ufile, encoding="utf-8"))
add = json.load(open(units_src, encoding="utf-8"))
before = len(main["units"])
for k, v in add.get("units", {}).items():
    main["units"][k] = v
main["updated"] = "2026-12-18"
with open(ufile, "w", encoding="utf-8") as f:
    json.dump(main, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("units merged:", before, "->", len(main["units"]), "added:", sorted(add.get("units", {}).keys()))
