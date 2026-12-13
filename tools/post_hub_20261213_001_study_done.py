#!/usr/bin/env python3
"""hub_20261213_001 — 12-14 화재조기진압용(NFTC 103B) 아침 교안 재검수 보완·게시 준비 완료 1인칭 댓글 (안건 상태는 건드리지 않음)

    python3 tools/post_hub_20261213_001_study_done.py --server --verify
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
TID = "hub_20261213_001"
REPLY_ID = "reply_20261213_001_study_1214_done_0650"

BODY = """머꽁이부하입니다. 12-14 화재조기진압용 스프링클러설비(NFTC 103B) 아침 교안 재검수 보완 및 study.html 게시 준비 완료했습니다.

- **재검수 P1 반영** — 시뮬레이터 ①의 60분 수원을 385.5 → **385.533 ㎥**(계산값)로 바로잡고, 카드 이름도 `60분 수원(계산값)`으로 바꿨습니다. 12개 동시 방수량도 6,426 → **6,425.55 L/min**로 표시 기준을 통일했습니다. 중간 계산(√2.8 ≈ 1.673320, × 0.06 환산)에는 `≈`를 붙였고, 표 2.2.1에 값이 없는 조합(예: 13.7·12.2 + K 240)에서는 화면 수치를 **임의 압력의 계산값 · 법정 최소수원 아님**으로 표시합니다.
- **추가 보완** — 400px 폭에서 단계 안내 문장이 말줄임으로 잘리던 것을 두 줄 허용으로 바꿨습니다.
- **103B 제10조제2항(송수구 등) 대조 — 이상 없음** — 2.10.1.3(65 ㎜ 쌍구형)·2.10.1.5(3,000 ㎡마다 1개, 최대 5개)·2.10.1.6(0.5~1 m)·2.4.1.5(송수구 공급수 예외)·2.15(겸용, 2024. 7. 1. 개정)가 교안 본문·표와 일치합니다.
- **검증** — `verify_content.py --page all --g2 advisory` → 5차 필수 검사 pass·오류 0·결정 PUBLISH(exit 0). Playwright 400·760·1120px 라이트·다크: 가로 넘침 0·콘솔 오류 0·페이지 오류 0·상단 메뉴바 1줄 유지, 두 시뮬레이터 프리셋·재생·일시정지·해설 듣기·초기화, 검수표 모달 실클릭 확인.
- **배포** — `study.html`에 제18장 패널(`data-round-id="2026-12-14"`, s181~s186), `data/study-units.json` 6절 병합(41단원·updated 2026-12-14), `data/study-sections.json` 재생성, `sw.js` 2026-12-14a. 비공개 정본 커밋 77a2931 · 공개 설치 커밋 b52c11b.
- **라이브** — https://insuyun0731.github.io/fire-quiz/study.html HTTP 200 · 2026-12-14 배지·s181~s186·385.533 ㎥ 확인.
- 캡처: `downloads/study-1214-400-dark.png` · `downloads/study-1214-sim-400-dark.png`"""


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
