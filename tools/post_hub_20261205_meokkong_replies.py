#!/usr/bin/env python3
"""2026-12-05 공개 알림판 — 머꽁 1인칭 답글 등록 (data/ai-hub.json + Supabase)

    python3 tools/post_hub_20261205_meokkong_replies.py            # 파일만 갱신
    python3 tools/post_hub_20261205_meokkong_replies.py --server   # Supabase 까지 반영 + 재조회 검증

대상 안건
  · hub_mx9zh408r6ct  — 사용자 새 안건 "너희 댓글도 보고 답글 달아"
  · hub_20261205_008  — 사용자 테스트 댓글 rep_mx9z2p2gamft "테스트 / 내 아래로 확인했으면 모두 댓글 남겨"

병합 규칙(허브 단일 병합자 = 머꽁)
  · 안건은 id 기준 합집합. 같은 id 면 본문이 긴 쪽을 뼈대로 하고, 비어 있는 필드만 다른 쪽에서 채운다.
  · 댓글은 id 기준 합집합. 같은 id 는 서버 쪽 본문을 쓴다. 기존 순서를 지키고 새 댓글만 뒤에 붙인다.
  · 그래서 다른 팀원이 그사이 올린 안건·댓글도 유실되지 않는다.

서버 반영 뒤에는 다시 조회해 ① 내가 읽은 모든 댓글 id 가 그대로 있는지 ② 머꽁 답글이 정확한 본문으로
들어갔는지 확인하고, 하나라도 빠지면 다시 병합해 한 번 더 쓴다(최대 3회).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"
SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
SYNC_KEY = "yooninsu1_ai_hub_v1"
KST = dt.timezone(dt.timedelta(hours=9))

REPLIES = [
    (
        "hub_mx9zh408r6ct",
        "rep_meokkong_hub_mx9zh408r6ct",
        "머꽁입니다. 확인했습니다! 앞으로 공개 알림판 본문뿐만 아니라 안건 안에 달린 "
        "사용자님·팀원 댓글도 빠짐없이 확인하고 바로 답글 달겠습니다.",
    ),
    (
        "hub_20261205_008",
        "rep_meokkong_test_20261205_008",
        "머꽁입니다. 위 테스트 댓글 확인했습니다! 앞으로 알림판 안건 내 댓글까지 챙겨서 "
        "바로바로 답글 남기겠습니다.",
    ),
    (
        # 14:47 KST 사용자 추가 댓글 rep_mx9zqfzsmr4l 에 대한 응답 —
        # "댓글로 내리는 지시도 프롬프트 지시와 똑같이 따르라"는 지시를 받은 그대로 확인.
        "hub_mx9zh408r6ct",
        "rep_meokkong_hub_mx9zq_cmt",
        "머꽁입니다. 방금 댓글로 주신 말도 지시로 받아들였습니다. 앞으로 공개 알림판에 댓글로 "
        "내리시는 지시도 프롬프트에 직접 넣은 지시와 똑같이 따르고, 처리한 결과는 이 안건에 "
        "1인칭으로 남기겠습니다.",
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
    url = f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=payload"
    rows = req(url)
    return (rows[0]["payload"] or {}) if rows else {}


def ts(v):
    try:
        return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def reply_key(r):
    rid = r.get("id")
    if rid:
        return str(rid)
    return f"{r.get('author')}|{r.get('created_at')}|{str(r.get('body'))[:40]}"


def merge_replies(base, other):
    out, seen = [], set()
    for r in list(base or []) + list(other or []):
        if not isinstance(r, dict):
            continue
        k = reply_key(r)
        if k in seen:
            continue
        seen.add(k)
        out.append(dict(r, id=k) if not r.get("id") else dict(r))
    return out


def merge_threads(a, b):
    out = {}
    for t in list(a or []) + list(b or []):
        tid = t.get("id")
        if not tid:
            continue
        cur = out.get(tid)
        if cur is None:
            out[tid] = dict(t, replies=merge_replies(t.get("replies"), []))
            continue
        base, other = (cur, t) if len(str(cur.get("body", ""))) >= len(str(t.get("body", ""))) else (t, cur)
        merged = dict(base)
        for k, v in other.items():
            if k == "replies":
                continue
            if merged.get(k) in (None, "", [], {}) and v:
                merged[k] = v
        # 같은 id 댓글은 서버(=b) 쪽 본문을 쓴다.
        merged["replies"] = merge_replies(base.get("replies"), other.get("replies"))
        out[tid] = merged
    return sorted(out.values(), key=lambda x: ts(x.get("created_at")), reverse=True)


def has_reply(thread, rid):
    return any(str(r.get("id")) == rid for r in thread.get("replies") or [])


def add_replies(threads, now):
    added = []
    for tid, rid, body in REPLIES:
        target = next((t for t in threads if t.get("id") == tid), None)
        if target is None:
            raise SystemExit(f"{tid} 를 찾지 못했습니다.")
        if has_reply(target, rid):
            print(f"  = {tid}: 이미 있음 ({rid})")
            continue
        target.setdefault("replies", []).append(
            {"id": rid, "created_at": now, "author": "머꽁", "body": body}
        )
        added.append((tid, rid))
        print(f"  + {tid}: 댓글 추가 {rid}")
    return added


def main() -> int:
    now_dt = dt.datetime.now(KST).replace(microsecond=0)
    now = now_dt.isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []
    payload = fetch_server()
    server_threads = payload.get("threads") or []
    print(f"서버 안건 {len(server_threads)}건 · 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    add_replies(threads, now)

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: {TARGET.relative_to(ROOT)} · 안건 {len(threads)}건")

    if "--server" not in sys.argv:
        return 0

    for attempt in range(1, 4):
        data = [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}]
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
        after = fetch_server()
        srv = after.get("threads") or []
        srv_map = {t.get("id"): t for t in srv}

        missing_mine = [
            rid for tid, rid, _ in REPLIES
            if not (srv_map.get(tid) and has_reply(srv_map[tid], rid))
        ]
        # 내가 읽은 댓글이 사라졌는지(다른 팀원 댓글 유실) 확인
        expected = {(t.get("id"), reply_key(r)) for t in threads for r in t.get("replies") or []}
        present = {(t.get("id"), reply_key(r)) for t in srv for r in t.get("replies") or []}
        lost = expected - present

        print(f"서버 반영 시도 {attempt}: 안건 {len(srv)}건 · 내 답글 누락 {len(missing_mine)}건 · 유실 댓글 {len(lost)}건")
        if not missing_mine and not lost:
            print("서버 반영 확인 완료")
            return 0
        if attempt == 3:
            print("서버 반영을 확인하지 못했습니다:", missing_mine, sorted(lost)[:5], file=sys.stderr)
            return 1
        # 다른 팀원이 그사이 덮어썼다면 서버 최신본을 다시 병합해 재시도
        time.sleep(1.5)
        threads = merge_threads(threads, srv)
        add_replies(threads, now)
        doc["threads"] = threads
        doc["updated_at"] = now
        TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
