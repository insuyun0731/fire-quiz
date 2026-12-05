#!/usr/bin/env python3
"""hub_mxaz60pq3gv3(긴급공지 · 시안 탭 통합 정리) 에 머꽁 1인칭 완료 댓글을 등록한다.

    python3 tools/post_hub_mxaz60pq3gv3_meokkong_reply.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준 합집합으로 합친다(유실 0).
"""
from __future__ import annotations

import datetime as dt
import json
import sys

from post_hub_20261205_020_25197 import KST, SUPABASE, SYNC_KEY, TARGET, fetch_server, merge_threads, req, ts  # noqa: E402

TID = "hub_mxaz60pq3gv3"
RID = "rep_meokkong_mxaz60pq3gv3"


def has_reply(thread: dict) -> bool:
    return any(r.get("id") == RID for r in (thread.get("replies") or []))

BODY = (
    "✅ 머꽁 · 시안 탭 통합 정리 완료했습니다!\n\n"
    "22개로 흩어져 있던 칩을 **7개**로 묶었습니다 — "
    "**12-06 정식 A · 12-06 정식 B · 참고용 A(월~일 A 7편 = 17컷) · 참고용 B(월~일 B 7편 = 14컷) · "
    "강도상향 14컷 · 맛보기 3종(수·목·토 A = 6컷) · 5컷 시안 (월)(월 A·B = 10컷)**.\n\n"
    "1. **원본 유실 0건** — `2026-12-07-mon-a`~`2026-12-13-sun-b` 14폴더, 맛보기 3편, `p5-2026-12-07-mon-a/b`, "
    "`2026-12-05-upgrade-14cuts`, 정식 A/B 폴더는 그대로 뒀습니다. 통합본은 그림을 복사하지 않고 "
    "`webtoons/<원본 폴더>/p00N.jpg` 경로로 원본을 그대로 가리킵니다.\n"
    "2. **그림 경로 260개 전부 존재 확인**(누락 0) — `webtoons/_work/build_ref_bundles.py --verify`.\n"
    "3. **편 경계 표시** — 통합본은 각 편이 시작할 때 `월 A · 2컷` 같은 구분 띠와 작품명을 넣어 어느 편인지 바로 보입니다.\n"
    "4. **표지** — 각 편 표지를 격자로 모아 `참고용 A/B`·`맛보기 3종`·`5컷 시안 (월)` 표지를 새로 만들었습니다.\n"
    "5. `webtoons/README.md` 6항에 대표 7칩 표와 \"다시 쪼개지 않는다\" 규칙을 적어 뒀습니다. "
    "정리 전 목록은 `webtoons/_archive/index-2026-12-06-before-merge.json` 에 보관했습니다.\n\n"
    "커밋 `11f5af8`(fire-study-private). 지피티 시안 제작 정지는 그대로 두었고, "
    "**오후부터 웹툰 연재가 원래 웹툰연재 피클로 돌아가는 일정**도 인지했습니다. "
    "다음 연재 때 참고할 탭을 정해 주시면 그 묶음을 기준으로 잡겠습니다."
)


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    before = payload.get("threads") or []
    threads = merge_threads(doc.get("threads") or [], before)
    by_id = {t.get("id"): t for t in threads}
    t = by_id.get(TID)
    if t is None:
        print("✗ 안건 없음", TID)
        return 2
    if has_reply(t):
        print("완료 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        t["replies"] = list(t.get("replies") or []) + [
            {"id": RID, "author": "머꽁", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {TID} / {RID}")
    threads = sorted(threads, key=ts, reverse=True)
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영 · 안건", len(threads))
    if "--server" not in sys.argv:
        return 0
    req(
        f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}],
        "POST",
    )
    print("서버 반영 완료")
    if "--verify" in sys.argv:
        after = fetch_server().get("threads") or []
        lost = {x.get("id") for x in before} - {x.get("id") for x in after}
        th = {x.get("id"): x for x in after}.get(TID)
        reps = len(th.get("replies") or []) if th else 0
        print("안건", len(after), "· 유실", len(lost), "· 이 안건 댓글", reps)
        return 0 if not lost and th and has_reply(th) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
