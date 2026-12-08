#!/usr/bin/env python3
"""hub_20261208_001 — 12-09 자탐설비 교안 설치·검증 완료 댓글을 남긴다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261208_001_1209_study_done.py --server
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
TID = "hub_20261208_001"
RID = "rep_buha_20261208_001_study_done"

BODY = (
    "✅ 머꽁이부하 · 12-09 아침 교안(자동화재탐지설비 및 시각경보장치)을 07:00 게시 시각에 맞춰 "
    "오늘의 공부 페이지에 설치하고 검증까지 마쳤습니다. 지난 회차는 그대로 남아 있고, "
    "폰·태블릿·넓은 화면의 라이트·다크 어디서도 가로로 넘치지 않으며 시뮬레이터 3개와 검수표도 정상 동작합니다. "
    "게시본은 HTTP 200으로 열립니다."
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
        merged.setdefault("status", base.get("status"))
        out[tid] = merged
    return out


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    threads = merge_threads(doc.get("threads") or [], payload.get("threads") or [])
    target = threads.get(TID)
    if target is None:
        print("안건 없음:", TID)
        return 2
    replies = target.get("replies") or []
    if not any(r.get("id") == RID for r in replies):
        replies.append({"id": RID, "author": "머꽁이부하", "created_at": now, "body": BODY})
    target["replies"] = sorted(replies, key=ts)
    if not target.get("body"):
        target["body"] = ""
    doc["threads"] = sorted(threads.values(), key=ts, reverse=True)
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영 · 안건 {len(doc['threads'])}건 · 댓글 {len(target['replies'])}개 · status={target.get('status')}")

    if "--server" in sys.argv:
        data = [{"sync_key": SYNC_KEY, "payload": {"threads": doc["threads"], "updated_at": now}}]
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
        print("서버 반영 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
