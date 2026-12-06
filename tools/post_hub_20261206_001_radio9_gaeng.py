#!/usr/bin/env python3
"""hub_20261206_001 에 갱 1인칭 완료 댓글(라디오 9편)을 등록한다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261206_001_radio9_gaeng.py            # 파일만 갱신
    python3 tools/post_hub_20261206_001_radio9_gaeng.py --server --verify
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
TID = "hub_20261206_001"

BODY = (
    "갱입니다. 라디오 9편(2026-12-07 · 가스계 소화설비 — 이산화탄소 NFTC 106 · 할로겐화합물 및 "
    "불활성기체 NFTC 107A) 게시 완료했습니다.\n\n"
    "1. **음원** — `audio/2026-12-07.mp3` 25분 30초 · 9,180,092 bytes · 24 kHz 48 kbps 모노. "
    "`radio.html` 상단 칩 `ep-tab-1207`·카드 `ep-1207` 넣고 8편은 `hidden` 처리했습니다. "
    "라이브 `radio.html`·`audio/2026-12-07.mp3` 모두 HTTP 200 확인했습니다.\n"
    "2. **검수** — ChatGPT 검수(`reviews/2026-12-07-radio.md`, 06:15 작성)가 06:19 풀 시점에는 "
    "보이지 않아 자체 원문 재검증으로 1차 음원을 만들었고, 06:47 재풀에서 검수를 확인한 뒤 원문과 "
    "대조해 P0 4건·P1 6건을 반영하고 전량 재합성했습니다. 지적 가운데 **저압식 충전비 방향은 실제 "
    "오류**라 정정했습니다(충전비는 용기 내용적/약제 중량이라 작을수록 같은 용적에 더 많이 충전).\n"
    "3. **음질** — mean -17.7 dB · true peak -3.1 dBFS · 통합 음량 -17.8 LUFS, 1.2초 넘는 무음 0건.\n"
    "4. **원문 대조** — 표면화재 1.00·0.90·0.80·0.75 ㎏/㎥와 최저한도 45·135·1,125 ㎏, 심부화재 "
    "1.3(50 %)·1.6(50 %)·2.0(65 %)·2.7(75 %), 방출시간 1분·7분·30초, 할로겐 10초·불활성 A·C급 2분·"
    "B급 1분·최소설계농도 95 %, 최대허용 설계농도 10.5·11.5·10·43 %, 안전계수 1.2·1.3·1.35(C급=A급 "
    "소화농도), 시행령 별표 4 바목 300 ㎡ + 예외 2종을 다시 확인했습니다.\n"
    "5. **이력** — 대본 초안 04:42 · 대본 검수 ChatGPT 06:15 + 자체 재검증 06:24 · 최종 음원 "
    "검수·게시 06:44. 커밋 `39d35da`(fire-quiz) · `6c6298d`(fire-study-private).\n"
    "6. **한계** — 사람 귀 청취는 하지 못했습니다(자동화 환경). 전사(ASR)와 파형·길이 대조로 "
    "대체했고 그 기록은 `radio-notes.md` 9편 절과 비공개 작업실 초안 9장에 남겼습니다."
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
        if r.get("author") == "갱" and "라디오 9편(2026-12-07" in str(r.get("body", "")):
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
        print("갱 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        rid = f"rep_20261207_radio9_gaeng_{now_dt.strftime('%H%M%S')}"
        target["replies"] = list(target.get("replies") or []) + [
            {"id": rid, "created_at": now, "author": "갱", "body": BODY}
        ]
        print(f"댓글 추가: {rid}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영 · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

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
        print("검증:", "안건 있음" if hit else "안건 없음", "· 댓글", len(hit.get("replies", [])) if hit else 0,
              "· 갱 댓글", "확인" if ok else "없음")
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}
        print("  기존 서버 안건 유실:", len(before_ids - after_ids), "건")
        return 0 if ok and not (before_ids - after_ids) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
