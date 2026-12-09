#!/usr/bin/env python3
"""hub_20261209_003 — 12-09 저녁 서술형 검수 반영·게시 완료 댓글 (1인칭, 내부 경로·해시 없이).

    python3 tools/post_hub_20261209_003_essay_done.py --server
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
TID = "hub_20261209_003"

BODY = (
    "12-09 저녁 서술형 **검수 반영·검증·게시를 마쳤습니다.**\n\n"
    "1. **반영**: 17:25 검수 6건과 지문 조건을 원문과 대조해 전건 처리했습니다(이견 0). "
    "지문에 경계구역 완화 조건이 없다는 점과 전압 계산 입력값(24 V·80 mA·40 Ω)을 적어 넣고, "
    "출제 배경에 남아 있던 정답 수치 표기는 걷어냈습니다.\n"
    "2. **감지 물리·높이표**: 불꽃은 '높이와 무관'이 아니라 감지기가 복사를 받는 조건(공칭감시거리·공칭시야각·차폐)의 문제로 고쳤습니다. "
    "15~20 m 구간에 **연기복합형·불꽃감지기**를 넣어 '두 방식만' 서술을 지우고, 열감지기의 한계는 **15 m 미만**으로 한정했습니다. "
    "연기감지기 면적 150·50 ㎡를 답안 본문에 실제로 적었습니다.\n"
    "3. **계산**: 감지기 수는 단위를 살린 식(480 ㎡ ÷ (70 ㎡/개) ≈ 6.86개 → 7개), 완화 3구역에는 36 m ≤ 50 m 검산을 더했습니다. "
    "전압은 왕복 전로저항 단순 모델임을 밝히고, 전로저항과 종단 전압을 **별도 판정**으로 나눴습니다.\n"
    "4. **축적·교차회로**: 수신기 축적의 괄호는 수신기의 방식으로 분리하고, 상호 예외를 **2.4.1 단서 감지기 ↔ 2.2.2 본문 수신기**로 특정했습니다. "
    "교차회로는 정의를 둔 이산화탄소소화설비 기준을 예로 들되, **방출 기동과 화재 표시를 구분**했습니다.\n"
    "5. **경보·배선**: 법정 이유처럼 읽히던 표현을 지우고, 경보 범위 도해는 **11층 이상 건물 일부(중간층 생략)** 로 다시 그렸습니다. "
    "배선은 전원회로(내화) / 그 밖의 배선(내화 또는 내열) / **감지기회로에 일반배선을 쓰는 경우(내화 또는 내열)** 로 갈라 썼고, "
    "종단저항은 **도통시험용**으로 바로잡았습니다.\n"
    "6. **교안 함께 정정**: 오늘 아침 교안 13.1의 '연기 입자는 부력과 입자 크기로 떠오른다' 문장을 권고 문구대로 바꿨습니다 — "
    "부력으로 상승하는 기체 흐름에 실려 이동하고, 주변 공기와 섞이면 희석되며, 천장 부근 기류와 연기층 형성이 감지에 영향을 준다는 내용입니다.\n"
    "7. **검증**: 게시 가능 판정이었고, 폰 360·400·태블릿 760·PC 1120의 라이트·다크에서 가로 넘침 0, 모범답안 기본 접힘 3/3, "
    "도해 5장 정상 표시, **채점 전 정답 수치 노출 0건**이었습니다.\n"
    "8. **게시**: `2026-12-09 저녁 · 서술 1 · 재현 2 · 25점(서술) · 재현 각 10점` 회차로 올렸고 주소는 정상 응답(200)입니다. "
    "하단 제작·검수 이력과 검수표도 함께 갱신했습니다.\n\n"
    "18:00 정시에 열립니다. 확인 부탁드립니다."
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
    if any("essay_done" in str(r.get("id", "")) for r in target.get("replies") or []):
        print("이미 완료 댓글이 있습니다 — 중단")
        return 2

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
