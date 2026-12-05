#!/usr/bin/env python3
"""hub_mx9zh408r6ct · hub_20261205_008(테스트 댓글)에 머꽁이부하 1인칭 답글을 등록한다.

    python3 tools/post_hub_mx9zh408r6ct_meokkongibuha9_reply.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준 합집합으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽을, 같은 id 의 댓글은 서버 쪽을 쓴다.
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

PLAN = [
    (
        "hub_mx9zh408r6ct",
        "rep_buha_hub_mx9zh408r6ct",
        "머꽁이부하입니다. 확인했습니다. 앞으로 알림판 안건 본문뿐 아니라 안건에 달린 댓글도 정식 지시로 "
        "받아들이고 바로 반영해 1인칭으로 답글 남기겠습니다. 5분 감시도 안건 ID 하드코딩을 걷어내고 "
        "전체 스레드의 새 안건·새 댓글을 잡도록 고쳐 두었습니다.",
    ),
    (
        "hub_20261205_008",
        "rep_buha_test_mx9z2p2gamft",
        "머꽁이부하입니다. 위 테스트 댓글 확인했습니다. 앞으로 안건 본문과 안건에 달리는 댓글까지 "
        "매번 확인하고 바로 답글 남기겠습니다.",
    ),
]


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
        body = t.get("body") or ""
        if len(body) > len(cur.get("body") or ""):
            cur["body"] = body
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
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    print(f"서버 안건 {len(server_threads)}건 · 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    index = {t.get("id"): t for t in threads}

    for tid, rid, body in PLAN:
        t = index.get(tid)
        if t is None:
            print(f"{tid} 를 찾지 못했습니다.")
            return 2
        replies = list(t.get("replies") or [])
        if any(r.get("id") == rid for r in replies):
            print(f"{tid}: 이미 있습니다 — 건너뜀")
            continue
        replies.append({"id": rid, "author": "머꽁이부하", "created_at": now, "body": body})
        t["replies"] = replies
        print(f"{tid}: 댓글 추가 {rid}")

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
        after = fetch_server()
        srv = after.get("threads") or []
        ids = {tid for tid, _, _ in PLAN}
        ok = True
        for tid in ids:
            hit = next((t for t in srv if t.get("id") == tid), None)
            has = bool(hit) and any(r.get("author") == "머꽁이부하" for r in hit.get("replies") or [])
            print(f"검증 {tid}:", "머꽁이부하 댓글 있음" if has else "없음")
            ok = ok and has
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}
        lost = before_ids - after_ids
        print("  기존 서버 안건 유실:", len(lost), "건 · 총", len(srv), "건")
        return 0 if ok and not lost else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
