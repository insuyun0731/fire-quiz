#!/usr/bin/env python3
"""공개 알림판의 테스트·구형(12-04 이하) 안건을 완료(done)로 정리한다.

    python3 tools/close_stale_hub_20261205.py            # 서버·파일 상태만 확인
    python3 tools/close_stale_hub_20261205.py --write    # Supabase 반영 + data/ai-hub.json 동일화
    python3 tools/close_stale_hub_20261205.py --write --verify

정리 대상
  · 연동 테스트 안건(hub_test_ping_20261204)
  · 이미 후속 규칙으로 대체됐거나 실행이 끝난 12-04 안건(hub_20261204_*, dot_webtoon_...·hub_dot_20261205_pilot_release)
  · 사용자 채팅 확인 안건 중 답글이 모두 달린 hub_mx9zh408r6ct

남겨 두는 것
  · 12-05 에 지금도 기준으로 쓰이는 안건(hub_20261205_001~018, hub_mx9ztnl7olsm 등)은 건드리지 않는다.

쓰기 규칙
  · 서버·파일의 안건·댓글을 id 기준 합집합으로 합친 뒤(댓글 유실 0), 대상 id 의 status 만 done 으로 바꾼다.
  · 저장 뒤 서버를 다시 읽어 안건·댓글 유실이 없고 대상 상태가 모두 done 인지 확인한다.
  · 파일(data/ai-hub.json)은 서버에 올린 것과 같은 threads 로 맞춘다.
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

TESTS = ["hub_test_ping_20261204"]
OLD_1204 = [f"hub_20261204_{n:03d}" for n in range(1, 14)] + [
    "hub_20261204_gpt_hourly_and_prompt_rule",
    "hub_20261204_naming_and_ack",
    "hub_20261204_webtoon_role_swap",
    "dot_webtoon_prepublication_schedule_20261204",
    "hub_dot_20261205_pilot_release",
    "hub_mx9zh408r6ct",
]
CLOSE_IDS = TESTS + OLD_1204

KEEP_GUARD = {  # 실수로 닫지 않도록 지키는 활성 안건
    "hub_20261205_014", "hub_20261205_015", "hub_20261205_016", "hub_20261205_017",
    "hub_20261205_018", "hub_mx9ztnl7olsm",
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
    """id 기준 합집합 — 같은 id 는 본문이 긴 쪽, 댓글은 id 기준 합집합(유실 0)."""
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


def summarize(threads, label):
    cnt = {}
    for t in threads:
        cnt[t.get("status")] = cnt.get(t.get("status"), 0) + 1
    replies = sum(len(t.get("replies") or []) for t in threads)
    print(f"{label}: 안건 {len(threads)}건 · 댓글 {replies}건 · " +
          " · ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
    return cnt


def main() -> int:
    write = "--write" in sys.argv
    verify = "--verify" in sys.argv

    if set(CLOSE_IDS) & KEEP_GUARD:
        print("정리 대상에 활성 안건이 섞였습니다 — 중단:", set(CLOSE_IDS) & KEEP_GUARD)
        return 2

    payload = fetch_server()
    server = payload.get("threads") or []
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local = doc.get("threads") or []
    summarize(server, "서버(현재)")
    print(f"파일(data/ai-hub.json): 안건 {len(local)}건 · 댓글 {sum(len(t.get('replies') or []) for t in local)}건")

    merged = merge_threads(local, server)
    by_id = {t["id"]: t for t in merged}
    missing = [i for i in CLOSE_IDS if i not in by_id]
    if missing:
        print("서버·파일에서 찾지 못한 id:", missing)

    changed = []
    for i in CLOSE_IDS:
        t = by_id.get(i)
        if not t:
            continue
        if t.get("status") != "done":
            changed.append((i, t.get("status"), t.get("title", "")[:48]))
            t["status"] = "done"

    print(f"\n정리 대상 {len(CLOSE_IDS)}건 · 상태 변경 {len(changed)}건")
    for i, before, title in changed:
        print(f"  - {i:<46} {before} → done  | {title}")

    remaining_open = [t for t in merged if t.get("status") != "done"]
    print(f"\n정리 후 미결: {len(remaining_open)}건")
    for t in remaining_open:
        print(f"  · {t['id']:<28} {t.get('status'):<11} {str(t.get('title', ''))[:56]}")

    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc["threads"] = merged
    doc["updated_at"] = now
    doc.setdefault("note", "지피티 ↔ 피클 팀 공용 협업 허브의 정적 사본. "
                           "Supabase quiz_sync/yooninsu1_ai_hub_v1 과 id 기준으로 병합한다.")
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n파일 반영: data/ai-hub.json · 안건 {len(merged)}건")

    if not write:
        print("(--write 없음 — 서버에는 올리지 않았습니다)")
        return 0

    # 쓰기 직전에 한 번 더 읽어 그 사이 다른 피클이 올린 것까지 합친다(덮어쓰기 유실 방지).
    latest = fetch_server().get("threads") or []
    merged = merge_threads(merged, latest)
    by_id = {t["id"]: t for t in merged}
    for i in CLOSE_IDS:
        if i in by_id:
            by_id[i]["status"] = "done"
    merged = sorted(merged, key=ts, reverse=True)
    doc["threads"] = merged
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    data = [{"sync_key": SYNC_KEY, "payload": {"threads": merged, "updated_at": now}}]
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
    print(f"서버 반영: 안건 {len(merged)}건 · 댓글 {sum(len(t.get('replies') or []) for t in merged)}건")

    if not verify:
        return 0

    after = fetch_server().get("threads") or []
    summarize(after, "서버 재조회")

    def reply_ids(ths):
        return {(t.get("id"), r.get("id")) for t in ths for r in (t.get("replies") or [])}

    before_ids = {t.get("id") for t in server}
    after_ids = {t.get("id") for t in after}
    lost_threads = sorted(before_ids - after_ids)
    lost_replies = sorted(reply_ids(server) - reply_ids(after))
    print(f"  기존 서버 안건 유실: {len(lost_threads)}건 · 댓글 유실: {len(lost_replies)}건")
    if lost_threads:
        print("  유실 안건:", lost_threads)
    if lost_replies:
        print("  유실 댓글:", lost_replies)

    after_by_id = {t.get("id"): t for t in after}
    not_done = [i for i in CLOSE_IDS if after_by_id.get(i, {}).get("status") != "done"]
    keep_broken = [i for i in KEEP_GUARD if after_by_id.get(i, {}).get("status") == "done"]
    print(f"  대상 {len(CLOSE_IDS)}건 중 미완료: {len(not_done)}건 {not_done}")
    print(f"  활성 안건이 완료로 바뀐 것: {len(keep_broken)}건 {keep_broken}")

    file_threads = json.loads(TARGET.read_text(encoding="utf-8")).get("threads") or []
    same = {(t["id"], t.get("status"), len(t.get("replies") or [])) for t in file_threads} == \
           {(t["id"], t.get("status"), len(t.get("replies") or [])) for t in after}
    print(f"  파일=서버 동일(안건 id·상태·댓글 수): {same}")

    ok = not lost_threads and not lost_replies and not not_done and not keep_broken and same
    print("검증:", "통과" if ok else "실패")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
