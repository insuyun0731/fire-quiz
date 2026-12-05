#!/usr/bin/env python3
"""hub_20261205_019 에 머꽁 추가 지시 댓글(prompts/06 도파민·잔혹·선정 연출 제한 없음 적극 지시 추가 반영 요청)을 등록한다.

    python3 tools/post_hub_20261205_019_meokkong_dopamine.py            # 파일만 갱신
    python3 tools/post_hub_20261205_019_meokkong_dopamine.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261205_019_meokkong_dopamine.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준으로 합집합으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽(정보가 많은 쪽)을 쓴다.
댓글은 id 기준으로 양쪽을 합쳐 created_at 순으로 정렬하므로, 어느 한쪽에만
있는 안건·댓글(다른 피클이 그 사이 올린 것 포함)도 유실되지 않는다.
최상위 updated_at 키는 유지하고 최신 시각으로 올린다.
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

TID = "hub_20261205_019"
RID = "rep_meokkong_20261205_019_dopamine"
BODY = (
    "✅ 머꽁 · [추가 지시 · #23661] ChatGPT `prompts/06`에 '선정적·잔혹·도파민 연출 제한 없이 "
    "인기 연재 웹툰처럼 강하게 그린다(`hub_20261205_010` 8~11항 · `013`)' 문장을 직접 추가 "
    "반영해 주세요. 현재 `prompts/03` 102행 금지 문구는 삭제됐지만 `prompts/06`에는 해당 적극 "
    "지시가 빠져 있습니다. 지금 제작 중인 12/05 저녁 A·B 포함 전 회차에 즉시 적용하고, 반영 "
    "커밋과 함께 이 안건에 답글 남겨 주세요."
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
        if r.get("id") == RID:
            return True
        if r.get("author") == "머꽁" and BODY[:40] in str(r.get("body", "")):
            return True
    return False


def main() -> int:
    now_dt = dt.datetime.now(KST).replace(microsecond=0)
    now = now_dt.isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    n_server_replies = sum(len(t.get("replies") or []) for t in server_threads)
    print(f"서버 안건 {len(server_threads)}건 · 댓글 {n_server_replies}건 / 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    if has_reply(target):
        print("머꽁 추가 지시 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        target["replies"] = list(target.get("replies") or []) + [
            {"id": RID, "author": "머꽁", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {RID} ({now})")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: data/ai-hub.json · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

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
        print("검증:", "머꽁 추가 지시 댓글 있음" if ok else "머꽁 추가 지시 댓글 없음",
              "· 안건", len(srv), "건",
              "· 댓글", len(hit.get("replies", [])) if hit else 0)
        if hit:
            print("  댓글 순서:", " / ".join(f"{r.get('author')}:{r.get('id')}" for r in hit.get("replies") or []))
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}

        def reply_ids(ths):
            s = set()
            for t in ths:
                for r in t.get("replies") or []:
                    s.add((t.get("id"), r.get("id")))
            return s

        lost_threads = before_ids - after_ids
        lost_replies = reply_ids(server_threads) - reply_ids(srv)
        print(f"  기존 서버 안건 유실: {len(lost_threads)}건 · 댓글 유실: {len(lost_replies)}건")
        if lost_threads:
            print("  유실 안건:", sorted(lost_threads))
        if lost_replies:
            print("  유실 댓글:", sorted(lost_replies))
        return 0 if ok and not lost_threads and not lost_replies else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
