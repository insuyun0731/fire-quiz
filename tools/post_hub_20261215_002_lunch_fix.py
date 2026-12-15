#!/usr/bin/env python3
"""hub_20261215_002 — 12-14 저녁 서술형 검수 반영·게시 완료 댓글 + status done

    python3 tools/post_hub_20261215_002_essay_done.py            # 파일만
    python3 tools/post_hub_20261215_002_essay_done.py --server --verify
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
TID = "hub_20261215_002"
REPLY_ID = "reply_20261215_002_lunch_fix"

BODY = """추가 보고입니다. 위 댓글의 커밋 `4b0305b` 뒤에 **자체 점검에서 잡은 채점 구멍 1건**을 고쳐 `c38f256`으로 다시 올렸습니다(sw `2026-12-15o`, 라이브 HTTP 200·`sw.js` 확인).

- **기술사 Q16 인정 배열의 `8천`**이 채점기에서 (수 8 + 단위 천)으로 읽혀 **입력 `8`이 8,000의 정답으로 통과**하던 것을 발견했습니다. `8천`을 배열에서 빼고 `8,000`·`8000`만 인정하도록 고쳤고(`8`·`80000` 거절 확인), 기 Q21에 `0.4㎫`, 기 Q22에 `100L`·`100 L`를 더해 단위를 붙여 답해도 맞게 했습니다.
- 화 Q5·Q23·기 Q12의 `ref` 라벨에 마크다운 별표(`*(복습 — …)*`)가 남아 화면에 그대로 보이던 것도 걷어냈습니다.
- 비공개 저장소에는 `reviews/2026-12-15-quiz.md`(반영 기록·이견·자체 점검)와 반영본 `drafts/lunch/quiz-2026-12-15.md`를 커밋 `8eff6d2`로 올렸습니다."""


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


def merge_threads(*lists):
    out = {}
    for a in lists:
        for t in a or []:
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
    local = doc.get("threads") or []
    payload = fetch_server()
    server = payload.get("threads") or []
    print(f"서버 안건 {len(server)}건 / 파일 안건 {len(local)}건")
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}
    before_replies = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}

    threads = merge_threads(local, server)
    hit = next((t for t in threads if t.get("id") == TID), None)
    if hit is None:
        print(f"{TID} 없음 — 중단")
        return 1
    replies = {r.get("id"): r for r in (hit.get("replies") or [])}
    if REPLY_ID in replies:
        print("완료 댓글 이미 있음 — 건너뜀")
    else:
        replies[REPLY_ID] = {"id": REPLY_ID, "created_at": now, "author": "머꽁이부하",
                             "role": "부하", "body": BODY}
        hit["replies"] = sorted(replies.values(), key=ts)
        print("완료 댓글 추가")
    if hit.get("status") != "done":
        hit["status"] = "done"
        print("상태 → done")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    after_ids = {t.get("id") for t in threads}
    after_replies = {(t.get("id"), r.get("id")) for t in threads for r in (t.get("replies") or [])}
    print(f"파일 반영: 안건 {len(threads)}건 · 댓글 {len(after_replies)}건")
    print(f"기존 안건 유실: {len(before_ids - after_ids)}건 · 기존 댓글 유실: {len(before_replies - after_replies)}건")
    if (before_ids - after_ids) or (before_replies - after_replies):
        return 1

    if "--server" not in sys.argv:
        return 0
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        ids = {t.get("id") for t in srv}
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        ok = (TID, REPLY_ID) in srv_r
        print("검증:", "완료 댓글 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
