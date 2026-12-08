#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hub_20261208_001 에 갱 1인칭 댓글(12-09 라디오 11편 완료)을 서버·파일에 등록한다.

    python3 tools/post_hub_20261208_001_radio_ep11.py --server --verify
"""
from __future__ import annotations
import datetime as dt, json, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"
SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
SYNC_KEY = "yooninsu1_ai_hub_v1"
KST = dt.timezone(dt.timedelta(hours=9))
TID = "hub_20261208_001"
RID = "rep_gaeng_20261209_radio11"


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


def ts(t):
    try:
        return dt.datetime.fromisoformat(str(t.get("created_at", "")).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def merge_threads(a, b):
    out = {}
    for t in list(a) + list(b):
        tid = t.get("id")
        if not tid:
            continue
        cur = out.get(tid)
        if cur is None:
            out[tid] = dict(t); continue
        base, other = (cur, t) if len(str(cur.get("body", ""))) >= len(str(t.get("body", ""))) else (t, cur)
        merged = dict(base)
        for k, v in other.items():
            if k in ("replies", "body"):
                continue
            if not merged.get(k) and v:
                merged[k] = v
        replies = {}
        for r in list(other.get("replies") or []) + list(base.get("replies") or []):
            rid = r.get("id") or f"{r.get('author')}|{r.get('created_at')}|{str(r.get('body'))[:40]}"
            replies[rid] = dict(r, id=rid)
        merged["replies"] = sorted(replies.values(), key=ts)
        out[tid] = merged
    return sorted(out.values(), key=ts, reverse=True)


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    server_threads = payload.get("threads") or []
    threads = merge_threads(doc.get("threads") or [], server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print("안건을 찾지 못했습니다"); return 2
    local = next((t for t in doc.get("threads") or [] if t.get("id") == TID), None)
    body = next((r["body"] for r in (local or {}).get("replies", []) if r.get("id") == RID), None)
    have = any(r.get("id") == RID for r in target.get("replies") or [])
    if have:
        print("이미 있습니다 — 추가하지 않습니다")
    else:
        if not body:
            print("파일에 댓글 본문이 없습니다"); return 2
        target["replies"] = list(target.get("replies") or []) + [
            {"id": RID, "author": "갱", "created_at": now, "body": body}]
        print("댓글 추가", RID)
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if "--server" in sys.argv:
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
            [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
        print("서버 반영 완료")
    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and any(r.get("id") == RID for r in hit.get("replies") or [])
        print("검증:", "댓글 있음" if ok else "댓글 없음", "· 서버 안건", len(srv), "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
