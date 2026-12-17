#!/usr/bin/env python3
"""hub_20261217_004 본문 문구 정정 — 게시판 분류가 '연재·게시'로 잡히도록 '주제 확정' 표현 제거.

entryType() 은 제목+본문 전체에서 /주제\\s*확정/ 을 먼저 보므로, 본문의 '주제 확정 안건'이라는
인용 표현 때문에 안건이 '주제확정'으로 분류되고 종목별 현황의 '문제 13:00 게시 완료'가 비었다.
제목은 그대로 두고 본문 한 구절만 고친다.

    python3 tools/update_hub_20261217_004_body.py --server --verify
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
TID = "hub_20261217_004"

OLD = "주제 확정 안건(hub_20261216_002)과 아침 교안·시뮬레이터(hub_20261217_003)에 이어지는 공개분입니다."
NEW = "어제 09:37 올린 주제 안건(hub_20261216_002)과 아침 교안·시뮬레이터(hub_20261217_003)에 이어지는 공개분입니다."


def req(url, data=None, method="GET"):
    headers = {"apikey": ANON, "Authorization": f"Bearer {ANON}", "Accept": "application/json"}
    body = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        body = json.dumps(data, ensure_ascii=False).encode()
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=30) as res:
        raw = res.read().decode("utf-8")
    return json.loads(raw) if raw.strip() else None


def fetch_server():
    url = f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=sync_key,payload"
    rows = req(url)
    return (rows[0].get("payload") or {}) if rows else {}


def ts(t):
    try:
        return dt.datetime.fromisoformat(str(t.get("created_at") or "").replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local = doc.get("threads") or []
    payload = fetch_server()
    server = payload.get("threads") or []

    merged = {}
    for lst in (local, server):
        for t in lst:
            merged[t.get("id")] = t
    threads = sorted(merged.values(), key=ts, reverse=True)

    hit = next((t for t in threads if t.get("id") == TID), None)
    if hit is None:
        print(f"{TID} 없음 — 먼저 게시 스크립트를 실행하세요")
        return 1
    body = hit.get("body") or ""
    if OLD in body:
        hit["body"] = body.replace(OLD, NEW)
        print("본문 문구 정정:", "주제 확정 안건 → 어제 09:37 올린 주제 안건")
    elif NEW in body:
        print("이미 정정됨")
    else:
        print("정정 대상 구절을 찾지 못했습니다")
        return 1
    # 다른 안건은 그대로 두고(서버·파일 어느 쪽이 최신이든 id 기준 병합), 목록만 다시 정렬한다.
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영:", len(threads), "건")

    if "--server" not in sys.argv:
        return 0
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        srv = (fetch_server().get("threads") or [])
        t = next((x for x in srv if x.get("id") == TID), None)
        b = (t or {}).get("body") or ""
        ok = NEW in b and "주제 확정" not in b
        print("검증:", "본문 정정 확인" if ok else "정정 확인 실패", "· 서버 안건", len(srv), "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
