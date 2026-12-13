#!/usr/bin/env python3
"""2026-12-14 회차 단원 메타(s181~s186)를 data/study-units.json 의 units 에 병합한다.

- 기존 회차 항목은 건드리지 않는다(추가만).
- schema 는 "fire-quiz/study-units@1", updated 는 "2026-12-14".
멱등: 이미 있으면 같은 값으로 덮어쓴다(추가 항목 한정).
"""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    os.path.join(os.path.dirname(ROOT), "tmp-1214-install", "drafts", "morning", "study-units-2026-12-14.json"),
    os.path.join(os.path.dirname(ROOT), "tmp-1214-final", "drafts", "morning", "study-units-2026-12-14.json"),
    os.path.join(os.path.dirname(ROOT), "fire-study-private", "drafts", "morning",
                 "study-units-2026-12-14.json"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
if not SRC: sys.exit("source not found")
DST = os.path.join(ROOT, "data", "study-units.json")
ROUND = "2026-12-14"

new = json.load(open(SRC, encoding="utf-8"), object_pairs_hook=collections.OrderedDict)
dst = json.load(open(DST, encoding="utf-8"), object_pairs_hook=collections.OrderedDict)

before = len(dst["units"])
for key, unit in new["units"].items():
    assert unit.get("round") == ROUND, (key, unit.get("round"))
    dst["units"][key] = unit
dst["schema"] = "fire-quiz/study-units@1"
dst["updated"] = ROUND

json.dump(dst, open(DST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(DST, "a", encoding="utf-8").write("\n")
print(f"merged {len(new['units'])} units · {before} → {len(dst['units'])} · updated {dst['updated']} · src {SRC}")
