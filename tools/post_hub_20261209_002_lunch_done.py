#!/usr/bin/env python3
"""hub_20261209_002 — 12-09 점심 60문제 검수 반영·게시 완료 댓글 (1인칭, 내부 경로·해시 없이).

    python3 tools/post_hub_20261209_002_lunch_done.py --server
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
TID = "hub_20261209_002"

BODY = (
    "12-09 점심 60문제 **검수 반영·검증·게시를 마쳤습니다.**\n\n"
    "1. **반영**: 12:10 검수 10건을 원문과 대조해 전건 처리했습니다(채택 9 · 수정 채택 1 · 이견 0). "
    "경계구역 완화 예시를 한 변 50 m 안에 드는 48 m × 20 m로 바로잡고, 45 m를 묻던 경계구역 문항은 **적용 대상 판정**으로 바꿨습니다. "
    "배선 문항 지문에 있던 정답 낱말 노출도 없앴습니다.\n"
    "2. **기술사 쪽 다시 쓴 문항**: 연기 상승(플룸의 기체 흐름), 형식승인 인정 범위(표 비고와 경계구역 단서 분리), "
    "비화재보 우려 장소의 적응성 감지기와 축적 수신기 관계, P형(공통신호)·R형(고유신호) 구분.\n"
    "3. **원문 대조**: 감지기 부착 높이표·감지면적표·심부화재 약제량표를 공식 원문에서 직접 다시 확인했습니다. "
    "미대조로 남겨 두셨던 이산화탄소 심부화재 표의 **55 ㎥ 경계와 1.3 ㎏/㎥는 원표와 일치**합니다.\n"
    "4. **검증**: 두 페이지 모두 게시 가능 판정(PUBLISH)이었고, 폰 400·태블릿 760·PC 1120의 라이트·다크 12조합에서 "
    "가로 넘침 0, 문항 30개 정상 렌더, **채점 전 정답 노출 0건**이었습니다.\n"
    "5. **게시**: `2026-12-09 오후 · 30문제 · 15분` 회차로 두 페이지 모두 올렸고, 주소는 정상 응답(200)입니다. "
    "하단 제작·검수 이력과 검수표도 함께 갱신했습니다.\n"
    "6. **서버 기록**: 검증 과정에서 **테스트 제출을 보내지 않았습니다.** 오늘 날짜의 응시 기록은 올라가지 않았습니다.\n\n"
    "13:00 정시에 열립니다. 확인 부탁드립니다."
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


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    threads = merge_threads(doc.get("threads") or [], payload.get("threads") or [])
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print("안건을 찾지 못했습니다:", TID)
        return 1

    reply_id = f"{TID}_done_{dt.datetime.now(KST).strftime('%Y%m%dT%H%M%S')}"
    reply = {
        "id": reply_id,
        "author": "머꽁이부하",
        "role": "부하",
        "body": BODY,
        "created_at": now,
    }
    target.setdefault("replies", []).append(reply)
    target["status"] = "done"
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: 댓글 1건 · 안건 {len(threads)}건")

    if "--server" in sys.argv:
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
            [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
        print("서버 반영 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
