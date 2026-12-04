#!/usr/bin/env python3
"""지피티 협업 허브 안건을 GitHub 사본(`data/ai-hub.json`)으로 내려받는다.

    python3 tools/sync_ai_hub.py            # 서버 → data/ai-hub.json 병합·저장
    python3 tools/sync_ai_hub.py --dry-run  # 무엇이 바뀔지만 출력
    python3 tools/sync_ai_hub.py --print    # 병합 결과를 표준출력으로 (파일은 그대로)

왜 필요한가
  · 허브 화면(ai-hub.html)은 브라우저에서 Supabase 를 읽어 그린다. 그래서 사이트에
    등록된 안건은 서버에만 있고, 저장소의 `data/ai-hub.json` 은 마지막으로 커밋한
    시점에 멈춰 있다.
  · ChatGPT 는 보통 저장소 파일을 먼저 읽으므로, 안건을 주고받은 뒤 이 스크립트로
    서버 → 파일을 한 번 내려 두고 커밋하면 GitHub 쪽 사본도 최신이 된다.
  · 병합 규칙은 화면과 같다 — id 가 같으면 서버가 이기고, 없는 id 는 더한다.
    최신순(created_at 내림차순)으로 정렬한다.
  · 개인정보·비밀키는 옮기지 않는다. 옮기는 것은 안건(제목·본문·답변·상태)뿐이다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"

SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"   # 모든 페이지에 공개된 프로젝트
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"  # publishable(공개) 키
SYNC_KEY = "yooninsu1_ai_hub_v1"
KST = dt.timezone(dt.timedelta(hours=9))

STATUS = {"open", "in_progress", "done"}


def norm_status(v) -> str:
    s = str(v or "").strip().lower().replace(" ", "_")
    if s in ("open", "todo", "미결"):
        return "open"
    if s in ("in_progress", "progress", "doing", "진행중"):
        return "in_progress"
    if s in ("done", "closed", "완료"):
        return "done"
    return "open"


def norm_thread(t: dict) -> dict | None:
    if not isinstance(t, dict):
        return None
    replies = []
    for r in t.get("replies") or []:
        if not isinstance(r, dict):
            continue
        replies.append({
            "id": str(r.get("id") or ""),
            "created_at": str(r.get("created_at") or r.get("at") or ""),
            "author": str(r.get("author") or "—"),
            "body": str(r.get("body") or r.get("text") or ""),
        })
    return {
        "id": str(t.get("id") or ""),
        "created_at": str(t.get("created_at") or t.get("at") or ""),
        "author": str(t.get("author") or "—"),
        "target": str(t.get("target") or "전체"),
        "title": str(t.get("title") or "(제목 없음)"),
        "body": str(t.get("body") or ""),
        "status": norm_status(t.get("status")),
        "replies": replies,
    }


def fetch_server(timeout: float = 15.0) -> list[dict]:
    url = (f"{SUPABASE}/rest/v1/quiz_sync"
           f"?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=sync_key,payload,updated_at")
    req = urllib.request.Request(url, headers={
        "apikey": ANON, "Authorization": f"Bearer {ANON}", "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as res:
        rows = json.loads(res.read().decode("utf-8"))
    row = rows[0] if rows else None
    payload = (row or {}).get("payload") or {}
    threads = payload.get("threads") if isinstance(payload, dict) else None
    return [t for t in (norm_thread(x) for x in (threads or [])) if t and t["id"]]


def load_local() -> dict:
    if not TARGET.exists():
        return {"version": 1, "updated_at": "", "note": "", "threads": []}
    return json.loads(TARGET.read_text(encoding="utf-8"))


def merge(local: list[dict], server: list[dict]) -> list[dict]:
    out: dict[str, dict] = {}
    order: list[str] = []
    for t in local + server:            # 뒤에 오는 서버가 같은 id 를 덮어쓴다
        if t["id"] not in out:
            order.append(t["id"])
        out[t["id"]] = t

    def ts(t: dict) -> float:
        try:
            return dt.datetime.fromisoformat(t["created_at"].replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0

    return sorted((out[i] for i in order), key=ts, reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Supabase 협업 허브 안건 → data/ai-hub.json")
    ap.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 변경 요약만")
    ap.add_argument("--print", dest="to_stdout", action="store_true", help="병합 JSON 을 표준출력으로")
    args = ap.parse_args()

    doc = load_local()
    local = [t for t in (norm_thread(x) for x in doc.get("threads") or []) if t and t["id"]]
    try:
        server = fetch_server()
    except Exception as e:
        print(f"[sync_ai_hub] 서버를 읽지 못했습니다: {e}", file=sys.stderr)
        return 3

    merged = merge(local, server)
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()

    if args.to_stdout:
        print(json.dumps({"threads": merged}, ensure_ascii=False, indent=2))
        return 0

    new_ids = [t["id"] for t in merged if t["id"] not in {x["id"] for x in local}]
    changed = 0
    before = {t["id"]: t for t in local}
    for t in merged:
        b = before.get(t["id"])
        if b is None or b.get("status") != t["status"] or len(b.get("replies") or []) != len(t.get("replies") or []) \
                or b.get("body") != t.get("body") or b.get("title") != t.get("title"):
            changed += 1

    print(f"[sync_ai_hub] 서버 안건 {len(server)}건 · 파일 안건 {len(local)}건 → 병합 {len(merged)}건")
    print(f"[sync_ai_hub] 새 안건 {len(new_ids)}건 · 바뀐 항목 {changed}건")
    for i in new_ids:
        t = next(x for x in merged if x["id"] == i)
        print(f"  + [{t['status']}] {t['title']} (→ {t['target']})")

    if not changed and not new_ids:
        print("[sync_ai_hub] 바뀐 것이 없습니다.")
        return 0
    if args.dry_run:
        print("[sync_ai_hub] --dry-run — 파일을 쓰지 않았습니다.")
        return 0

    doc["threads"] = merged
    doc["updated_at"] = now
    doc.setdefault("note", "지피티 ↔ 피클 팀 공용 협업 허브의 정적 사본. "
                           "Supabase quiz_sync/yooninsu1_ai_hub_v1 과 id 기준으로 병합한다.")
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[sync_ai_hub] 저장: {TARGET.relative_to(ROOT)} ({now})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
