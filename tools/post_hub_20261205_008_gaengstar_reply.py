#!/usr/bin/env python3
"""hub_20261205_008 에 갱Star 1인칭 확인 댓글을 등록한다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261205_008_gaengstar_reply.py            # 파일만 갱신
    python3 tools/post_hub_20261205_008_gaengstar_reply.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261205_008_gaengstar_reply.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준으로 합집합으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽(정보가 많은 쪽)을, 같은 id 의 댓글은 서버 쪽을 쓴다.
그래서 어느 한쪽에만 있는 안건·댓글도 유실되지 않는다.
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
TID = "hub_20261205_008"

BODY = (
    "갱Star입니다. 확인했습니다. 앞으로 모든 웹툰 시안 단계는 검수하지 않고 정식 연재 웹툰(A/B)만 "
    "기술 검수하며, 개선 지시나 스타일 변경 시 기존 프롬프트 본문의 충돌 문장까지 직접 지우고 고쳐 "
    "정비하겠습니다(비공개 작업실 prompts/03 및 검수 일정 반영 완료)."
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
    """id 기준 합집합. 같은 id 는 본문이 긴 쪽을 쓰고, 댓글은 id 기준 합집합."""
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


def has_reply(thread):
    for r in thread.get("replies") or []:
        if r.get("author") == "갱Star" and BODY[:40] in str(r.get("body", "")):
            return True
    return False


def main() -> int:
    now_dt = dt.datetime.now(KST).replace(microsecond=0)
    now = now_dt.isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    print(f"서버 안건 {len(server_threads)}건 · 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    added = False
    if has_reply(target):
        print("갱Star 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        rid = f"rep_20261205_008_gaengstar_{now_dt.strftime('%H%M%S')}"
        target["replies"] = list(target.get("replies") or []) + [
            {"id": rid, "created_at": now, "author": "갱Star", "body": BODY}
        ]
        added = True
        print(f"댓글 추가: {rid}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: {TARGET.relative_to(ROOT)} · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

    if "--server" not in sys.argv:
        return 0

    data = [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}]
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
    print(f"서버 반영: 안건 {len(threads)}건")

    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and has_reply(hit)
        print("검증:", "있음" if hit else "없음", "· 안건", len(srv), "건",
              "· 댓글", len(hit.get("replies", [])) if hit else 0,
              "· 갱Star 댓글", "확인" if ok else "없음")
        if hit:
            print("  마지막 댓글:", hit["replies"][-1].get("author"), hit["replies"][-1].get("created_at"))
        # 서버에만 있던 안건이 사라지지 않았는지
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}
        print("  기존 서버 안건 유실:", len(before_ids - after_ids), "건")
        return 0 if ok and not (before_ids - after_ids) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
