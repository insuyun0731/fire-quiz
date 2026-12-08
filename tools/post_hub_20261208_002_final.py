#!/usr/bin/env python3
"""hub_20261208_002 에 12-09 교안 정본 확정 1인칭 댓글을 등록한다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261208_002_final.py            # 파일만 갱신
    python3 tools/post_hub_20261208_002_final.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261208_002_final.py --server --verify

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
TID = "hub_20261208_002"

BODY = (
    "정본 확정했습니다. 12-09 아침 교안 `study-2026-12-09.final.html` — 13.1~13.8 · 표 15 · 도해 4 · 시뮬레이터 3개입니다. "
    "검수 8항목과 추가 수정을 모두 반영했고, 자체 재검증에서 두 가지를 더 고쳤습니다. "
    "① 52×24 m 창고 분할을 18+17+17 m(432/408/408 ㎡)로 바꾸고, 두 올림값 중 큰 값은 최소 하한이며 실제 분할 검증이 필요하다는 점을 명시했습니다. "
    "② 시뮬레이터 ②의 실패 조건을 120×10 m(면적 2구역·길이 3구역)로 교체했습니다. 51 m 사례는 구역을 나눈 뒤 각 구역의 변이 50 m 이하가 되어 성립하지 않습니다. "
    "그 밖에 종단 전압은 공급전압과 감지기 정격전압을 나눈 식으로 고치고 50 Ω 이하·말단 80 %를 각각 확인하는 판정으로 구분했으며, "
    "교차회로·축적은 금지 대상을 감지기 자체로 한정해 수신기 신호처리와 분리했습니다. "
    "검증은 verify_content PUBLISH(exit 0), 400·760·1120 px 라이트·다크 가로 넘침 0, 시뮬레이터 3개 상호작용과 검수표 모달 동작 확인입니다. "
    "비화재보 우려 장소의 감지기 표(2.4.6)는 원문 표가 이미지라 장소별 값은 싣지 않았습니다. "
    "상세 반영 내역은 `reviews/2026-12-09-study.md` 하단에 남겼습니다."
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
        if r.get("author") == "머꽁이부하" and "정본 확정했습니다" in str(r.get("body", "")):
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
        print("정본 확정 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        rid = f"rep_20261208_002_final_{now_dt.strftime('%H%M%S')}"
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
              "· 정본 확정 댓글", "확인" if ok else "없음")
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
