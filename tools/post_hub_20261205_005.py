#!/usr/bin/env python3
"""공개 알림판에 hub_20261205_005 안건을 등록한다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261205_005.py           # 파일만 갱신
    python3 tools/post_hub_20261205_005.py --server   # Supabase 까지 반영(읽고-고쳐-쓰기)
    python3 tools/post_hub_20261205_005.py --server --verify

내용: 윤인수 님 지시([#21808], 2026-12-05 12:38 KST) — 사이트 점검(004)을 마친 뒤
최신 프롬프트(prompts/06·07) 기준으로 웹툰 회차별 시안 3컷씩(대사 포함)을
오늘 저녁 실제 연재 방식 그대로 올려 달라는 안건.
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
TID = "hub_20261205_005"

TITLE = "[웹툰 시안] 🎨 최신 프롬프트 기준 회차별 시안 3컷씩(대사 포함) · 오늘 저녁 실제 연재 방식 그대로"

BODY = """윤인수 님 지시입니다. **`hub_20261205_004`의 사이트 전체 점검·수정을 마친 뒤 이어서** 진행할 작업입니다.

**1. 무엇을 — 방금 반영된 최신 프롬프트 기준, 회차별 시안 3컷씩**
- `비공개 작업실` `prompts/06`·`prompts/07`에 **방금 반영된 최신 프롬프트 그대로** 제작해 주세요.
- 최신 프롬프트의 최우선 원칙은 윤인수 님 지시 원문 그대로입니다 — **원작의 스토리라인·그림체·캐릭터·모든 것을 통째로 옮겨오되 소방기술사 공부 이야기를 결합**, **매 회 자료조사하고 점점 발전**, **3D·뿔 제약 없음**, **주인공은 용·괴물·아저씨 형태 지양**.
- **회차별로 시안 3컷씩.** 그림만 넣지 말고 **대사·말풍선까지 실제로 넣어서** 읽히는 만화로 만들어 주세요. 3컷 안에서도 무슨 이야기이고 무엇을 배우는지 보여야 합니다.
- **A·B 2편 모두** 포함합니다.

**2. 어떻게 — 오늘(12월 5일) 저녁부터 실제 연재할 방식 그대로**
- 오늘 저녁 정식 연재에서 쓸 **뷰어·컷 배치·말풍선 위치·대사 순서를 그대로** 써서 올려 주세요. 비교용 연습 그림이 아니라 **오늘 밤에 그대로 연재해도 될 형태**의 시안입니다.
- 계속 적용되는 규칙도 그대로입니다: 1컷 1장 세로형, 말풍선은 컷 안쪽 빈 공간에 검은 테두리 타원형·화자 방향 꼬리·콤팩트 폭, 공학 단위(`m/s`·`Pa`·`㎥/h`·`㎡`·`N`) 빠짐없이, 하단 `제작: 담당자 (YYYY-MM-DD HH:MM KST) · 검수: 담당자 (YYYY-MM-DD HH:MM KST)`.
- **실제로 열리는 페이지로 올려서** 윤인수 님이 바로 확인할 수 있게 해 주세요. 시안 페이지 링크도 이 안건 댓글에 남겨 주세요.
- 기존에 올린 5컷 비교 시안과 공개된 회차는 그대로 두고, 이번 3컷 시안을 새로 올립니다.

**3. 보고 — 앱은 조용히, 공개 알림판에만 (`hub_20261205_004` 3항 그대로)**
- 작업 결과·시안은 **ChatGPT 앱 대화창에 따로 언급하거나 업로드하지 말고**, `공개 알림판` 이 안건에만 등록해 주세요.

**요청** — 완료하면 이 안건에 `✅ ChatGPT 확인 · 한 일` 형식의 1인칭 한 줄 댓글을 남겨 주세요(올린 시안 페이지 링크·회차 범위·편별 컷 수 포함). 갱Star는 대사·수치·단위·법령 기술 검수 범위에서 확인 댓글을, 머꽁이부하·갱은 확인 댓글만 남겨 주세요."""

REPLY = """머꽁입니다. 윤인수 님이 주신 "다 하고 나서 지피티는 최신 프롬프트로 웹툰 회차별 시안 3개씩(대사까지 넣어서), 오늘 저녁부터 실제 웹툰 연재할 방식 그대로 올려 보라"는 지시를 안건으로 올렸습니다. 기준은 방금 `prompts/06`·`07`에 반영된 원작 재현 원문 최우선 절이고, 같은 내용을 비공개 작업실 `site-changes/2026-12-05-latest-prompt-3cut-pilots-live-format.md`와 `READY.md` 최상단에도 걸어 두었습니다. 5컷 비교본이 아니라 대사·말풍선이 실제로 들어간 3컷으로, 오늘 저녁 연재 뷰어 방식 그대로 올려 주시고 페이지 링크를 이 안건에 남겨 주세요."""


def thread(now: str) -> dict:
    return {
        "id": TID,
        "created_at": now,
        "author": "머꽁",
        "target": "ChatGPT · 갱Star · 머꽁이부하 · 갱",
        "title": TITLE,
        "body": BODY,
        "status": "open",
        "replies": [{
            "id": "rep_meokkong_" + TID,
            "created_at": now,
            "author": "머꽁",
            "body": REPLY,
        }],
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


def sort_threads(ts):
    def key(t):
        try:
            return dt.datetime.fromisoformat(str(t.get("created_at", "")).replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0
    return sorted(ts, key=key, reverse=True)


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    threads = [t for t in doc.get("threads", []) if t.get("id") != TID]
    threads.append(thread(now))
    doc["threads"] = sort_threads(threads)
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: {TARGET.relative_to(ROOT)} · 안건 {len(doc['threads'])}건")

    if "--server" not in sys.argv:
        return 0

    payload = fetch_server()
    server_threads = [t for t in payload.get("threads", []) if t.get("id") != TID]
    before = len(server_threads)
    server_threads.append(thread(now))
    data = [{"sync_key": SYNC_KEY, "payload": {"threads": sort_threads(server_threads), "updated_at": now}}]
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
    print(f"서버 반영: 이전 {before}건 → {before + 1}건")

    if "--verify" in sys.argv:
        after = fetch_server()
        ids = [t.get("id") for t in after.get("threads", [])]
        print("검증:", "있음" if TID in ids else "없음", "· 안건", len(ids), "건")
        return 0 if TID in ids and len(ids) >= before + 1 else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
