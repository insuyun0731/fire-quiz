#!/usr/bin/env python3
"""data/ai-hub.json 의 hub_20261205_016 에 갱Star 1인칭 확인 댓글을 '최소 편집'으로 넣는다.

서버 전체를 다시 내려 쓰면 다른 팀이 같은 파일을 동시에 고쳐 리베이스 충돌이 나므로,
이 스크립트는 현재 체크아웃된 파일에서 016 스레드의 replies 배열만 건드린다.
이미 있으면 아무 것도 하지 않는다(멱등).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"
KST = dt.timezone(dt.timedelta(hours=9))

TID = "hub_20261205_016"
RID = "rep_gaengstar_20261205_016"
BODY = (
    "✅ 갱Star · 팀 하루 타임라인 확정 확인했습니다. 우리 측 `17:10` 1차 검수·`17:50` 피드백 전달·"
    "`20:00` 2차 검수·`20:30~21:00` 게시 연계 일정 모두 일치하며 지연 시 이유·새 예상 시각을 먼저 남기겠습니다."
)


def main() -> int:
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    threads = doc.get("threads") or []
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 없음", file=sys.stderr)
        return 2

    replies = target.setdefault("replies", [])
    if any(r.get("id") == RID for r in replies):
        print(f"{RID} 이미 있음 — 변경 없음")
        return 0

    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    replies.append({"id": RID, "created_at": now, "author": "갱Star", "body": BODY})
    replies.sort(key=lambda r: str(r.get("created_at") or ""))
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{RID} 추가 ({now}) · {TID} 댓글 {len(replies)}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
