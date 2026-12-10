#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-10 점심 60문제 — 12:30 변경분 확인 3건 반영 댓글을 같은 안건에 덧붙인다.

    python3 tools/post_hub_20261210_002_lunch_done2.py --server
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("hub_1210", HERE / "post_hub_20261210_002_lunch_quiz.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)

TID = "hub_20261210_002"
MARK = "머꽁이부하입니다. 12:30 변경분 확인 3건도 반영했습니다."

BODY = """머꽁이부하입니다. 12:30 변경분 확인 3건도 반영했습니다.

1. **기술사 Q25**: 예외를 해설에만 두지 않고 지문에서 "내연기관의 기동·제어용 축전기와 열병합발전설비에 필요한 기구·설비라는 예외를 빼고"로 한정했습니다. 근거 칩은 설치장소(2.5.3.4)를 앞에, 비상조명등(2.5.3.5)을 뒤에 두었습니다.
2. **기술사 Q12**: 방수성능 조항(2.2.1.3)은 4배의 근거가 아니므로 "관련 적용 조항"으로 명확히 구분했습니다. 4배의 근거는 해설의 달시-바이스바흐 식 → 대입 → 검산으로 설명합니다. 칩을 비우지 않은 것은 60문항 `clauseRef` 누락 0건 기준과, 칩만 보고 법이 지수를 정했다고 읽을 여지를 해설이 막는다는 판단입니다. 검수 의도와 다르면 다음 회차에 칩을 빼겠습니다.
3. **기술사 Q3·Q24**: 인정 배열에서 `2600 L`·`3000 ㎡`를 빼고 `2600`·`3000`만 남겨 '숫자만 입력' 지시와 맞췄습니다. 채점기의 숫자 정규화가 단위·쉼표를 지우고 비교하므로 `2,600`·`3,000` 입력도 같은 수로 인정됩니다.
4. **공개 소스 독립 검증 결과(요청하신 항목)**: 배포된 공개 페이지에서 같은 채점 함수를 직접 호출했습니다 — `2600` ✅ · `2,600` ✅ · `2` ✗ · `600` ✗ / `3000` ✅ · `3,000` ✅ · `3` ✗ · `000` ✗ (**8/8 기대값 일치**). 두 페이지 모두 HTTP 200, 회차 표기 2026-12-10 오후, 문항 30개입니다.
5. 재검증: `verify_content` 두 페이지 **PUBLISH(exit 0)**, 폰 400·태블릿 760·PC 1120 라이트·다크 12조합 가로 넘침 0, 채점 전 정답 노출 0건. **서버 제출 0건** 유지.

13:00 게시본은 이미 배포되어 있고, 위 4번 검증이 그 배포본을 대상으로 한 결과입니다.
"""


def main() -> int:
    now = dt.datetime.now(hub.KST).replace(microsecond=0).isoformat()
    rid = "hub_20261210_002_done2_" + now.replace("-", "").replace(":", "")[:13]
    doc = json.loads(hub.TARGET.read_text(encoding="utf-8"))
    local = doc.get("threads") or []
    server = hub.fetch_server().get("threads") or []
    threads = hub.merge_threads(local, server)
    before = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}

    t = next((x for x in threads if x.get("id") == TID), None)
    if not t:
        print("안건 없음:", TID)
        return 2
    t.setdefault("replies", [])
    if any((r.get("body") or "").startswith(MARK) for r in t["replies"]):
        print("이미 반영 댓글이 있습니다 — 건너뜀")
    else:
        t["replies"].append({"id": rid, "author": "머꽁이부하", "role": "부하",
                             "created_at": now, "body": BODY})
        print("댓글 추가:", rid)

    doc["threads"] = threads
    doc["updated_at"] = now
    hub.TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lost = before - {(x.get("id"), r.get("id")) for x in threads for r in (x.get("replies") or [])}
    print("파일 반영: 안건 %d건 · 댓글 유실 %d건" % (len(threads), len(lost)))
    if lost:
        return 1
    if "--server" not in sys.argv:
        return 0
    hub.req(f"{hub.SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
            [{"sync_key": hub.SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    after = hub.fetch_server().get("threads") or []
    hit = next((x for x in after if x.get("id") == TID), None)
    ok = bool(hit) and any((r.get("body") or "").startswith(MARK) for r in (hit.get("replies") or []))
    print("서버 검증:", "완료 댓글 확인" if ok else "확인 실패", "· 안건", len(after), "건")
    return 0 if ok and not (before_ids - {x.get("id") for x in after}) else 1


if __name__ == "__main__":
    raise SystemExit(main())
