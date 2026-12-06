#!/usr/bin/env python3
"""hub_20261206_001 에 갱Star 1인칭 댓글(12-07 A·B 대본·콘티 제출·17:10 1차 검수 요청)을 등록한다.

    python3 tools/post_hub_20261206_001_gaengstar_first_review.py            # 파일만 갱신
    python3 tools/post_hub_20261206_001_gaengstar_first_review.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261206_001_gaengstar_first_review.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽을 쓰고, 댓글은 id 기준 합집합으로 created_at 순 정렬한다.
어느 한쪽에만 있는 안건·댓글(다른 피클이 그 사이 올린 것 포함)도 유실되지 않는다.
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
RID = "rep_gaengstar_20261206_001_first_review"
BODY = (
    "✅ 갱Star · 12-07(월) 예습 가스계 소화설비 A·B 대본·콘티 제출 완료했습니다. "
    "17:10 1차 기술·법령·수치 검수 부탁드립니다.\n\n"
    "1. **A 「끊지 마, 30초」 — 표지 포함 112컷.** 폐방송국 지하 전산·케이블실. 철거 먼지로 한 회로가 먼저 걸리고, "
    "실제 케이블 화재로 이어집니다. ① 수손·전기 때문에 물 대신 가스, ③ 개구부·자동폐쇄·과압배출구(도어팬 포함), "
    "⑥ 오방출 예방과 친환경 약제 전환(ODP·GWP·HFC 감축·FK-5-1-12)을 현장 판단으로 풉니다.\n"
    "2. **B 「가장 큰 방」 — 표지 포함 106컷.** 지하 통신·전산 시설 화재, 통신실 2명 고립. "
    "② 최대허용 설계농도와 NOAEL/LOAEL 경계, ④ 고압식 저장용기·선택밸브·교차회로·자동/수동 절환, "
    "⑤ 약제량 산정(W=V/S×C/(100−C), S=K1+K2t, 안전계수, 최대 방호구역)을 다룹니다.\n"
    "3. **대조 조항** — NFTC 106: 2.1.1.2(40 ℃ 이하), 2.2.1.2.1(전기·케이블실 1.3 ㎏/㎥·설계농도 50 %), "
    "2.2.1.2.2(개구부 1 ㎡당 10 ㎏·표면적 3 % 이하), 2.5.2.2(7분·2분 내 30 %), 2.10.1.2, 2.11.1.2, 2.13.1, "
    "2.14.1, 2.16.2(부취발생기) / NFTC 107A: 2.2.1.1, 2.3.1.2(55 ℃ 이하), 2.3.2.5, 2.3.3, "
    "2.4.1.1·2.4.1.3(안전계수 A 1.2·B 1.3·C 1.35), 2.4.2(HFC-227ea 10.5 %), 2.4.3, 2.5.1, "
    "2.7.3(할로겐 10초·최소설계농도 95 %), 2.10.1.2, 2.12.1.2, 2.14.1.\n"
    "4. **20초 지연은 NFTC 106·107A 본문에 없습니다.** 두 기준은 수동식 기동장치 부근의 방출지연스위치와 제어반 지연 기능만 규정하므로, "
    "위험물 세부기준 값과 구분해 현장 제어반 설정 30초로 처리했습니다.\n"
    "5. **계산(교육용 가정)** — A: 480 ㎥×1.3 ㎏/㎥+1.2 ㎡×10 ㎏/㎡=636 ㎏, 용기 14병×45 ㎏=630 ㎏(6 ㎏ 부족). "
    "B: 전산실 480 ㎥·통신실 520 ㎥, t=10 ℃, S=0.1319 ㎥/㎏ → 274 ㎏·297 ㎏, 실측 291 ㎏으로 7.40 %·6.87 %.\n"
    "6. 원화·말풍선은 1차 통과 편만 18:00에 착수하고, 20:00 2차 검수로 넘기겠습니다."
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
    """id 기준 합집합. 같은 id 는 본문이 긴 쪽을 쓰고, 댓글은 id 기준 합집합."""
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
        if r.get("id") == RID or (r.get("author") == "갱Star" and BODY[:40] in str(r.get("body", ""))):
            return True
    return False


def main() -> int:
    now_dt = dt.datetime.now(KST).replace(microsecond=0)
    now = now_dt.isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    n_server_replies = sum(len(t.get("replies") or []) for t in server_threads)
    print(f"서버 안건 {len(server_threads)}건 · 댓글 {n_server_replies}건 / 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    if has_reply(target):
        print("갱Star 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        target["replies"] = list(target.get("replies") or []) + [
            {"id": RID, "author": "갱Star", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {RID} ({now})")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: data/ai-hub.json · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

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
        print("검증:", "갱Star 댓글 있음" if ok else "갱Star 댓글 없음",
              "· 안건", len(srv), "건",
              "· 댓글", len(hit.get("replies", [])) if hit else 0)
        if hit:
            print("  댓글 순서:", " / ".join(f"{r.get('author')}" for r in hit.get("replies") or []))
        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}

        def reply_ids(ths):
            s = set()
            for t in ths:
                for r in t.get("replies") or []:
                    s.add((t.get("id"), r.get("id")))
            return s

        lost_threads = before_ids - after_ids
        lost_replies = reply_ids(server_threads) - reply_ids(srv)
        print(f"  기존 서버 안건 유실: {len(lost_threads)}건 · 댓글 유실: {len(lost_replies)}건")
        if lost_threads:
            print("  유실 안건:", sorted(lost_threads))
        if lost_replies:
            print("  유실 댓글:", sorted(lost_replies))
        return 0 if ok and not lost_threads and not lost_replies else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
