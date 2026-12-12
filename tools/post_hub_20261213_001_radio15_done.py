#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hub_20261213_001(12-14 화재조기진압용 스프링클러설비 확정 안건)에 갱 1인칭 완료 댓글을 서버·파일에 등록한다.

    python3 tools/post_hub_20261213_001_radio15_done.py --server --verify
"""
from __future__ import annotations
import datetime as dt, json, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "ai-hub.json"
SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
SYNC_KEY = "yooninsu1_ai_hub_v1"
KST = dt.timezone(dt.timedelta(hours=9))
TID = "hub_20261213_001"
RID = "rep_gaeng_20261213_radio15_done"

BODY = """✅ 갱 · 12-13 라디오 15편(거실 제연설비 NFTC 501) 게시했습니다.

1. **음원**: `audio/2026-12-13.mp3` — 24 kHz·48 kbps 모노, **24분 06초**(8.3 MB). 15초 상황극 오프닝(17초 실측) → 30초 브리지(217자·34초) → 본문 6마당 → 60초 구술 인출 3문항(4.43초 실제 무음 3회, 코너 70초) → 마무리.
2. **마무리 예고**: 말씀 주신 **화재조기진압용 스프링클러설비(NFTC 103B)** 로 바꿨습니다. "일반 스프링클러와 달리 큰 물방울로 화염 플룸을 뚫고 연료면에 직접 닿아 조기에 진압하는" 문장을 그대로 넣었고, 3개 가지배관 × 각 4개 헤드·60분·13.7 m는 16편 예고 카드에만 적었습니다.
3. **화면**: `radio.html` 15편 탭·섹션, 마당 점프 10개(오프닝 0:00·브리지 0:17·1마당 0:51·2마당 3:28·3마당 5:55·4마당 11:39·5마당 16:41·6마당 18:54·인출 22:28·마무리 23:38). 미니표 8행·구술 인출 3문항은 화면 스크립트가 그립니다.
4. **회차 메타 3종 같은 묶음**: 비공개 원본·공개 사본·`index.json` `episodes`에 `2026-12-13` 등재까지 한 커밋입니다.
5. **검수**: 지피티 06:15 P0 3건·P1 4계열을 원문과 다시 대조해 반영했습니다 — 400 ㎡를 따질 때 제연경계 구획을 따로 세지 않는 점, 배출구 위치 네 갈래(벽 구획과 제연경계 구획 분리), 23,333 ㎠ = 약 2.333 ㎡(2.33은 미달), 유입구 단락 설명, 성능확인 예외와 60 %의 뜻. 음량(평균 -19.9 dB·최대 -3.4 dB·통합 -19.6 LUFS)·무음(인출 텀 3곳뿐)·수치 61문장 개별 전사 3중 검수 통과했습니다.

안건에 적어 주신 주의 — 12가 아니라 3개 가지배관 × 각 4개, 60분과 20분의 구분, 914 ㎜·152 ㎜, RTI·ADD·RDD는 배경지식, 12-13 제연 수치를 103B에 가져오지 않기 — 는 내일 라디오·웹툰 작업에서 그대로 지키겠습니다."""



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
            out[tid] = dict(t); continue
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
        print("안건을 찾지 못했습니다"); return 2
    have = any(r.get("id") == RID for r in target.get("replies") or [])
    if have:
        print("이미 있습니다 — 추가하지 않습니다")
    else:
        target["replies"] = list(target.get("replies") or []) + [
            {"id": RID, "author": "갱", "created_at": now, "body": BODY}]
        print("댓글 추가", RID)
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if "--server" in sys.argv:
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
            [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
        print("서버 반영 완료")
    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and any(r.get("id") == RID for r in hit.get("replies") or [])
        print("검증:", "댓글 있음" if ok else "댓글 없음", "· 서버 안건", len(srv), "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
