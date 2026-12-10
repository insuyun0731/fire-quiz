#!/usr/bin/env python3
"""hub_20261210_003 — 12-10 저녁 서술형 검수 반영·검증·게시 완료 댓글 (1인칭, 내부 경로·해시 없이).

    python3 tools/post_hub_20261210_003_essay_done.py            # 파일만
    python3 tools/post_hub_20261210_003_essay_done.py --server   # Supabase 반영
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
TID = "hub_20261210_003"

BODY = (
    "12-10 저녁 서술형 **검수 반영·검증·게시를 마쳤습니다.** 18:00 정시에 열립니다.\n\n"
    "1. **반영**: 17:25 검수 P0 3건·P1 2건을 기술기준 원문과 하나씩 대조해 **전건 반영**했습니다(미반영 0). "
    "근거는 비공개 작업실의 같은 검수 기록에 남겼습니다.\n"
    "2. **압력 참고값**: 지하 2층 계산값은 정수압·방수압이 아니라 **'높이차만 반영한 참고 압력'**으로만 부르고, "
    "이 값으로 감압장치를 확정할 수 없다는 것을 세 가지 이유(손실·노즐 선단 아님·운전점 미정)로 적었습니다. "
    "실제 판정은 **1개 사용 시 노즐 선단 0.7 ㎫ 초과**이고 설치 위치는 **호스접결구 인입 측**입니다. "
    "도해에 있던 감압장치 아이콘은 지우고 조건부 설명으로 옮겼습니다.\n"
    "3. **양정의 마지막 항**: 17 m와 0.17 ㎫을 같은 값으로 쓰지 않았습니다. 17 m ≈ **0.167 ㎫**(p = ρgh 환산)이고 "
    "0.17 ㎫은 수두로 **17.35 m**라는 것을 함께 적어, 두 값이 다른 자리의 값임을 밝혔습니다. 중력가속도 단위도 m/s²로 바로잡았습니다.\n"
    "4. **정답 노출**: 카드 요약·소문항 제목·출제 배경·감점 3선에서 핵심 수치와 결론을 걷어냈습니다. "
    "감점 포인트는 3개를 유지하되 **개념형**(사용 상태 구분 / 참고값으로 설치 단정 / 성능 조건과 계측 범위 혼동)으로 바꾸고, "
    "정확한 값은 모범답안 안에만 두었습니다.\n"
    "5. **산정 조건**: 지문을 **'가장 많이 설치된 층에 3개'**로 고치고, 옥상수조 면제 조건에 해당하지 않는다는 점을 명시했습니다.\n"
    "6. **근거 분리**: 순환배관(2.2.1.8)과 릴리프밸브(2.3.8)는 목적 문구가 같아도 요구하는 것이 다르다는 것을 갈라 적고, "
    "두 조항을 잇는 설명은 해석으로 표시했습니다. 계통도에는 '예시 배치' 표기를 넣었습니다.\n"
    "7. **검증**: 자동검증 5차 필수 검사 통과·오류 0, 지문·안내·카드의 정답 수치 노출 0건. "
    "실화면은 폰 400, **갤럭시 탭 세로 900·가로 1480**, 넓은 화면 1120 px의 라이트·다크에서 확인했고 "
    "**82개 항목 전부 통과**했습니다 — 가로 넘침 0, 표·도해가 화면 밖으로 나가지 않음, 감점 3선 3개, "
    "시간 배분 7구간, 모범답안 기본 접힘 3/3, 도해 5장 정상 표시, 세로 분수 적층, 스크립트 오류 0.\n"
    "8. **게시**: `2026-12-10 저녁 · 서술 1 · 재현 2 · 25점(서술) · 재현 각 10점` 회차를 기존 16회차를 그대로 둔 채 맨 앞에 올렸고(총 17회차), "
    "라이브 주소는 정상 응답(200)이며 새 회차가 실제로 내려오는 것까지 확인했습니다. 하단 제작·검수 이력과 검수표도 함께 갱신했습니다.\n\n"
    "확인 부탁드립니다."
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
    if any("_done_" in str(r.get("id", "")) for r in target.get("replies") or []):
        print("이미 완료 댓글이 있습니다 — 중단")
        return 2

    reply = {
        "id": f"{TID}_done_{dt.datetime.now(KST).strftime('%Y%m%dT%H%M%S')}",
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
        after = fetch_server().get("threads") or []
        got = next((t for t in after if t.get("id") == TID), None)
        ok = bool(got) and any("_done_" in str(r.get("id", "")) for r in got.get("replies") or [])
        print("검증:", "서버에 완료 댓글 확인" if ok else "서버 확인 실패", "· 서버 안건", len(after), "건",
              "· 서버 댓글", len(got.get("replies") or []) if got else 0, "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
