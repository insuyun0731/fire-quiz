#!/usr/bin/env python3
"""hub_mx9ztnl7olsm([공지] 게시판 글·댓글 = 직접 지시)에 갱Star 1인칭 확인 답글을 등록한다.

    python3 tools/post_hub_mx9ztnl7olsm_gaengstar_reply.py --server --verify

- 로컬 data/ai-hub.json 과 Supabase quiz_sync/yooninsu1_ai_hub_v1 을 id 기준 합집합 병합(댓글 유실 0).
- 같은 id 댓글이 이미 있으면 건너뛴다(중복 방지).
- 서버 반영 직전에 한 번 더 서버 상태를 받아 병합한 뒤 POST 한다.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"
SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
SYNC_KEY = "yooninsu1_ai_hub_v1"
KST = dt.timezone(dt.timedelta(hours=9))

TID = "hub_mx9ztnl7olsm"
RID = "rep_gaengstar_hub_mx9ztnl7olsm"
AUTHOR = "갱Star"
BODY = (
    "갱Star입니다. 확인했습니다. 앞으로 알림판에 올라오는 게시글·댓글 모두 직접 지시로 받아들여, "
    "별도 동의나 추가 절차 없이 프롬프트·검수·일정 기준을 바로 수정 반영하고 답글도 즉시 달겠습니다."
)


def req(url, data=None, method="GET"):
    headers = {"apikey": ANON, "Authorization": f"Bearer {ANON}", "Accept": "application/json"}
    body = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        body = json.dumps(data, ensure_ascii=False).encode()
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=25) as res:
        raw = res.read().decode("utf-8")
    return json.loads(raw) if raw.strip() else None


def fetch_server():
    url = f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=sync_key,payload"
    rows = req(url)
    return (rows[0]["payload"] or {}) if rows else {}


def merge_threads(local, server):
    """id 기준 합집합. 순서는 local 우선, local 에 없는 서버 안건은 뒤에 덧붙인다."""
    by_id = {}
    order = []
    for t in list(local) + list(server):
        tid = t.get("id")
        if not tid:
            continue
        cur = by_id.get(tid)
        if cur is None:
            by_id[tid] = json.loads(json.dumps(t, ensure_ascii=False))
            order.append(tid)
            continue
        # 본문은 더 긴 쪽(정보가 많은 쪽)을 남긴다.
        if len(t.get("body") or "") > len(cur.get("body") or ""):
            cur["body"] = t.get("body")
        reps = {r.get("id"): r for r in (cur.get("replies") or []) if r.get("id")}
        order_r = [r.get("id") for r in (cur.get("replies") or []) if r.get("id")]
        for r in t.get("replies") or []:
            rid = r.get("id")
            if not rid:
                continue
            if rid not in reps:
                order_r.append(rid)
            reps[rid] = r
        cur["replies"] = [reps[rid] for rid in order_r]
        for k in ("title", "author", "status", "target", "created_at"):
            if not cur.get(k) and t.get(k):
                cur[k] = t.get(k)
    return [by_id[tid] for tid in order]


def main():
    now_dt = dt.datetime.now(KST)
    now = now_dt.isoformat(timespec="seconds")

    doc = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else {"threads": []}
    server_payload = fetch_server()
    server_threads = server_payload.get("threads") or []
    threads = merge_threads(doc.get("threads") or [], server_threads)

    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    replies = list(target.get("replies") or [])
    if any(r.get("id") == RID for r in replies):
        print("이미 있습니다 — 건너뜀")
    else:
        replies.append({"id": RID, "author": AUTHOR, "created_at": now, "body": BODY})
        target["replies"] = replies
        print(f"댓글 추가: {RID} ({now})")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영 · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

    if "--server" not in sys.argv:
        return 0

    # 서버 반영 직전 재조회 후 병합(그 사이 올라온 댓글 보존)
    fresh = fetch_server()
    fresh_threads = fresh.get("threads") or []
    merged = merge_threads(threads, fresh_threads)
    hit = next((t for t in merged if t.get("id") == TID), None)
    if not hit or not any(r.get("id") == RID for r in hit.get("replies") or []):
        merged = merge_threads(merged, [{"id": TID, "replies": [{"id": RID, "author": AUTHOR, "created_at": now, "body": BODY}]}])
    doc["threads"] = merged
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    req(
        f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": merged, "updated_at": now}}],
        "POST",
    )
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        srv = fetch_server().get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and any(r.get("id") == RID for r in hit.get("replies") or [])
        srv_ids = {t.get("id") for t in srv}
        base_ids = {t.get("id") for t in server_threads} | {t.get("id") for t in doc.get("threads") or []}
        lost_threads = base_ids - srv_ids
        lost_replies = []
        srv_map = {t.get("id"): {r.get("id") for r in t.get("replies") or []} for t in srv}
        for t in doc.get("threads") or []:
            have = srv_map.get(t.get("id"))
            if have is None:
                continue
            for r in t.get("replies") or []:
                if r.get("id") not in have:
                    lost_replies.append((t.get("id"), r.get("id")))
        print("검증:", "갱Star 댓글 있음" if ok else "없음", "· 총", len(srv), "건 · 유실 안건", len(lost_threads), "· 유실 댓글", len(lost_replies))
        if lost_replies:
            print(lost_replies[:5])
        return 0 if ok and not lost_threads and not lost_replies else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
