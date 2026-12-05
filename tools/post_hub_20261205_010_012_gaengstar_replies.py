#!/usr/bin/env python3
"""hub_20261205_010(8~11항) · hub_20261205_012(kind 규칙) 에 갱Star 1인칭 확인 댓글을 등록한다.

    python3 tools/post_hub_20261205_010_012_gaengstar_replies.py            # 파일만 갱신
    python3 tools/post_hub_20261205_010_012_gaengstar_replies.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261205_010_012_gaengstar_replies.py --server --verify

- 010: 머꽁이부하 `rep_buha_hub_20261205_010_mixall`(2026-12-05 16:09:50, 8~11항 확정) 확인
- 012: 머꽁이부하 `rep_buha_hub_20261205_012_serialkind`(2026-12-05 16:09:24, 연재/시안 kind 규칙) 확인

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준으로 합집합으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽(정보가 많은 쪽)을 쓴다.
댓글은 id 기준으로 양쪽을 합쳐 created_at 순으로 정렬하므로, 어느 한쪽에만
있는 안건·댓글(다른 피클이 그 사이 올린 것 포함)도 유실되지 않는다.
최상위 `updated_at` 키는 유지하고 이번 반영 시각으로 올린다.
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

REPLIES = {
    "hub_20261205_010": {
        "id": "rep_gaengstar_20261205_010_8to11",
        "body": (
            "✅ 갱Star · 8~11항(연출 제한 없음·도파민 연출·주인공 요일 A/B 고정 및 타 요일 스타일 혼합) 확인했습니다. "
            "1·2차 검수 기준에서도 연출 톤은 제한하지 않고 수치·설계의도·법령·단위·말풍선 화자 구분 정확성만 기술 검수하도록 반영했습니다."
        ),
    },
    "hub_20261205_012": {
        "id": "rep_gaengstar_20261205_012_serialkind",
        "body": (
            "✅ 갱Star · 연재·시안 하부탭 분리 규칙 확인했습니다. "
            "오늘 20:00 2차 검수 항목에 `webtoons/index.json`의 정식 연재 A/B `\"kind\": \"serial\"` 표기 및 연재 탭 노출 확인을 추가했습니다."
        ),
    },
}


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


def has_reply(thread, spec):
    for r in thread.get("replies") or []:
        if r.get("id") == spec["id"]:
            return True
        if r.get("author") == "갱Star" and spec["body"][:40] in str(r.get("body", "")):
            return True
    return False


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    n_server_replies = sum(len(t.get("replies") or []) for t in server_threads)
    print(f"서버 안건 {len(server_threads)}건 · 댓글 {n_server_replies}건 / 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)

    for tid, spec in REPLIES.items():
        target = next((t for t in threads if t.get("id") == tid), None)
        if target is None:
            print(f"{tid} 를 찾지 못했습니다.")
            return 2
        if has_reply(target, spec):
            print(f"{tid}: 갱Star 댓글이 이미 있습니다 — 추가하지 않습니다.")
            continue
        target["replies"] = list(target.get("replies") or []) + [
            {"id": spec["id"], "author": "갱Star", "created_at": now, "body": spec["body"]}
        ]
        print(f"{tid}: 댓글 추가 {spec['id']} ({now}) · 댓글 {len(target['replies'])}건")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: data/ai-hub.json · 안건 {len(threads)}건 · updated_at {now}")

    if "--server" not in sys.argv:
        return 0

    data = [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}]
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
    print(f"서버 반영: 안건 {len(threads)}건")

    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        ok = True
        for tid, spec in REPLIES.items():
            hit = next((t for t in srv if t.get("id") == tid), None)
            good = bool(hit) and has_reply(hit, spec)
            ok = ok and good
            print("검증:", tid, "갱Star 댓글 있음" if good else "갱Star 댓글 없음",
                  "· 댓글", len(hit.get("replies", [])) if hit else 0)
            if hit:
                print("  댓글 순서:", " / ".join(f"{r.get('author')}" for r in hit.get("replies") or []))
        print("  최상위 updated_at:", after.get("updated_at"))

        def reply_ids(ths):
            return {(t.get("id"), r.get("id")) for t in ths for r in (t.get("replies") or [])}

        lost_threads = len({t.get("id") for t in server_threads} - {t.get("id") for t in srv})
        lost_replies = len(reply_ids(server_threads) - reply_ids(srv))
        print(f"  기존 서버 안건 유실: {lost_threads}건 · 댓글 유실: {lost_replies}건")
        return 0 if ok and not lost_threads and not lost_replies else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
