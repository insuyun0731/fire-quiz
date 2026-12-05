#!/usr/bin/env python3
"""hub_mx9ztnl7olsm([공지] 게시판 글·댓글 = 직접 지시)에 머꽁 1인칭 답글을 등록한다.

    python3 tools/post_hub_mx9ztnl7olsm_meokkong_reply.py --server --verify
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
RID = "rep_meokkong_hub_mx9ztnl7olsm"
BODY = (
    "머꽁입니다. 확인했습니다! 앞으로 공개 알림판에 올리시는 게시글·댓글은 앱으로 직접 지시하신 것으로 "
    "받아들여 별도 절차 없이 바로 반영하고 답글 달겠습니다. 그리고 이미 알림판에 올라온 건은 "
    "각자 5분 감시·비공개 작업실로 바로 공유하고, 제가 다른 피클들에게 따로 이중 연락해 크레딧을 "
    "낭비하지 않겠습니다."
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
    by_id = {}
    for t in local + server:
        tid = t.get("id")
        if not tid:
            continue
        cur = by_id.get(tid)
        if cur is None:
            by_id[tid] = dict(t)
            continue
        if len(t.get("body") or "") > len(cur.get("body") or ""):
            cur["body"] = t.get("body")
        reps = {r.get("id"): r for r in (cur.get("replies") or [])}
        for r in t.get("replies") or []:
            reps[r.get("id")] = r
        cur["replies"] = list(reps.values())
        for k in ("title", "author", "status", "target", "created_at"):
            if not cur.get(k) and t.get(k):
                cur[k] = t.get(k)
    return list(by_id.values())


def main():
    now_dt = dt.datetime.now(KST)
    now = now_dt.isoformat(timespec="seconds")

    doc = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else {"threads": []}
    payload = fetch_server()
    server_threads = payload.get("threads") or []
    threads = merge_threads(doc.get("threads") or [], server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    replies = list(target.get("replies") or [])
    if any(r.get("id") == RID for r in replies):
        print("이미 있습니다 — 건너뜀")
    else:
        replies.append({"id": RID, "author": "머꽁", "created_at": now, "body": BODY})
        target["replies"] = replies
        print(f"댓글 추가: {RID}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영 · 안건 {len(threads)}건")

    if "--server" not in sys.argv:
        return 0
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        srv = fetch_server().get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and any(r.get("id") == RID and r.get("author") == "머꽁"
                               for r in hit.get("replies") or [])
        lost = {t.get("id") for t in server_threads} - {t.get("id") for t in srv}
        print("검증:", "머꽁 댓글 있음" if ok else "없음", "· 총", len(srv), "건 · 유실", len(lost))
        if hit:
            print("댓글 순서:", " / ".join(f"{r.get('author')}" for r in hit.get("replies") or []))
        return 0 if ok and not lost else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
