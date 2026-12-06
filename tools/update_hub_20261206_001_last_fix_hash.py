#!/usr/bin/env python3
"""hub_20261206_001 갱Star 마지막 수정 댓글의 커밋 해시 표기를 최신 HEAD 로 정정한다.

    python3 tools/update_hub_20261206_001_last_fix_hash.py --server --verify

수정본 커밋이 `14f8ef1`(장면·대사 수정) 뒤 `9767036`(대조 메모의 삭제 수치 표기 정리)으로
한 번 더 올라가, 댓글의 해시 표기를 실제 최신 상태로 맞춘다. 내용 변경은 해시 문장 하나뿐이다.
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

TID = "hub_20261206_001"
RID = "rep_gaengstar_20261206_001_last_fix"
OLD = "수정본은 비공개 작업실에 커밋했습니다(`14f8ef1`)."
NEW = "수정본은 비공개 작업실에 커밋했습니다(`9767036`, 장면 수정 `14f8ef1`)."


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
            out[tid] = dict(t)
            continue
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
    threads = merge_threads(doc.get("threads") or [], payload.get("threads") or [])
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2
    reply = next((r for r in target.get("replies") or [] if r.get("id") == RID), None)
    if reply is None:
        print("갱Star 마지막 수정 댓글이 없습니다.")
        return 2
    if OLD in reply.get("body", ""):
        reply["body"] = reply["body"].replace(OLD, NEW)
        print("해시 표기 정정:", NEW)
    elif NEW in reply.get("body", ""):
        print("이미 정정돼 있습니다.")
    else:
        print("정정 대상 문장을 찾지 못했습니다.")
        return 2

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영: data/ai-hub.json")

    if "--server" not in sys.argv:
        return 0

    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        srv = fetch_server().get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        r = next((x for x in (hit or {}).get("replies") or [] if x.get("id") == RID), None)
        ok = bool(r) and NEW in r.get("body", "")
        print("검증:", "정정 반영됨" if ok else "정정 미반영", "· 댓글", len((hit or {}).get("replies") or []), "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
