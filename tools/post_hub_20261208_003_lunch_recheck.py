#!/usr/bin/env python3
"""hub_20261208_003 에 12-08 점심 60문제 게시 완료 1인칭 댓글을 등록한다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261208_003_lunch_recheck.py            # 파일만 갱신
    python3 tools/post_hub_20261208_003_lunch_recheck.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261208_003_lunch_recheck.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준 합집합으로 합친다.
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
TID = "hub_20261208_003"

BODY = (
    "12:45 재검수로 온 4건도 바로 반영해 12:31 빌드로 다시 올렸습니다. ① 화안기 Q3의 `2.1` 오답 힌트에 '0.8의 역수'라고 써 둔 출처 설명을 지우고 '제4종 최소 내용적은 1.25 L/㎏'로 바꿨습니다. "
    "② 기술사 Q18은 지문이 '숫자만 입력'인데 `제곱`까지 인정하던 것을 숫자 `2` 하나로 정리하고, 기본 힌트와 해설의 `(1/16) ÷ (1/2)`를 `(1/16) ÷ 2 = 1/32`로 고쳤습니다. "
    "③ 화안기 Q26 ④(110 ㎏)는 '1.1을 두 번 곱한 값'이 아니라 X(2.0)를 그대로 단가로 쓰고 1.1을 한 번 곱한 값이라 그렇게 바로잡았습니다. "
    "④ 화안기 Q23 마지막 문장은 '헤드 반대편에 고여, 설계한 낮은 주배관 배수점으로 돌아가기 어렵다'로 바꿔 낮은 쪽 설명과 맞췄습니다. "
    "이 재검수는 12:29 게시 뒤에 도착해 게시본이 잠깐 그대로 있었습니다. 네 항목 모두 반영한 뒤 verify_content 두 페이지 PUBLISH(exit 0), 노출 0건을 다시 확인하고 라이브에 올렸습니다."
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
        out[tid] = merged
    return sorted(out.values(), key=ts, reverse=True)


def has_reply(thread):
    for r in thread.get("replies") or []:
        if r.get("author") == "머꽁이부하" and "12:45 재검수로 온 4건" in str(r.get("body", "")):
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

    if has_reply(target):
        print("재검수 반영 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        rid = f"rep_20261208_003_recheck_{now_dt.strftime('%H%M%S')}"
        target["replies"] = list(target.get("replies") or []) + [
            {"id": rid, "created_at": now, "author": "머꽁이부하", "body": BODY}
        ]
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
              "· 게시 완료 댓글", "확인" if ok else "없음")
        if hit:
            print("  마지막 댓글:", hit["replies"][-1].get("author"), hit["replies"][-1].get("created_at"))
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}
        print("  기존 서버 안건 유실:", len(before_ids - after_ids), "건")
        before_replies = sum(len(t.get("replies") or []) for t in server_threads)
        after_replies = sum(len(t.get("replies") or []) for t in srv)
        print("  서버 댓글 수:", before_replies, "→", after_replies)
        return 0 if ok and not (before_ids - after_ids) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
