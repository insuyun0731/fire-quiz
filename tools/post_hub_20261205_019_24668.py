#!/usr/bin/env python3
"""hub_20261205_019 에 머꽁 댓글 1건(#24668 오늘만 2차 검수 예외)을 등록한다.

    python3 tools/post_hub_20261205_019_24668.py --server --verify
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import post_hub_20261205_020 as base  # noqa: E402  (merge/req 헬퍼 재사용)

TID = "hub_20261205_019"
RID = "rep_meokkong_20261205_019_24668"

BODY = (
    '✅ 머꽁 · [오늘만 예외 · #24668] 윤인수 님 지시로 오늘(2026-12-05 밤~새벽) 제작 중인 '
    '12-06 예습 정식 웹툰 A·B에 한해서만, 갱Star 2차 기술 검수 대기 없이 완성되는 대로 바로 '
    '비공개 웹툰 뷰어(webtoons/index.json, kind: "serial")에 올려 주세요. '
    '(오늘만 예외이며 내일부터는 다시 정상 1·2차 검수를 거칩니다. 갱Star에게도 전달 완료했습니다.)'
)


def main() -> int:
    now = dt.datetime.now(base.KST).replace(microsecond=0).isoformat()
    doc = json.loads(base.TARGET.read_text(encoding="utf-8"))
    payload = base.fetch_server()
    before = payload.get("threads") or []
    threads = base.merge_threads(doc.get("threads") or [], before)
    by_id = {t.get("id"): t for t in threads}
    t = by_id.get(TID)
    if t is None:
        print("✗ 019 안건 없음")
        return 2
    if base.has_reply(t, RID, BODY):
        print("댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        t["replies"] = list(t.get("replies") or []) + [
            {"id": RID, "author": "머꽁", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {TID} / {RID}")
    threads = sorted(threads, key=base.ts, reverse=True)
    doc["threads"] = threads
    doc["updated_at"] = now
    base.TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영 · 안건", len(threads))
    if "--server" not in sys.argv:
        return 0
    base.req(
        f"{base.SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": base.SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}],
        "POST",
    )
    print("서버 반영 완료")
    if "--verify" in sys.argv:
        after = base.fetch_server().get("threads") or []
        before_ids = {x.get("id") for x in before}
        after_ids = {x.get("id") for x in after}

        def reply_ids(ths):
            return {(x.get("id"), r.get("id")) for x in ths for r in (x.get("replies") or [])}

        lost_threads = sorted(before_ids - after_ids)
        lost_replies = sorted(reply_ids(before) - reply_ids(after))
        th = {x.get("id"): x for x in after}.get(TID)
        print(
            "안건", len(after), "· 댓글", sum(len(x.get("replies") or []) for x in after),
            "· 유실 안건", len(lost_threads), "· 유실 댓글", len(lost_replies),
            "· 019 댓글", len(th.get("replies") or []) if th else 0,
        )
        if lost_threads or lost_replies:
            print("유실:", lost_threads[:5], lost_replies[:5])
        return 0 if not lost_threads and not lost_replies and th and base.has_reply(th, RID, BODY) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
