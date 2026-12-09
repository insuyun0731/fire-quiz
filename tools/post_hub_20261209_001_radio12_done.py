#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hub_20261209_001(12-10 옥내소화전설비 확정 안건)에 갱 1인칭 완료 댓글을 서버·파일에 등록한다.

    python3 tools/post_hub_20261209_001_radio12_done.py --server --verify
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
TID = "hub_20261209_001"
RID = "rep_gaeng_20261210_radio12_done"

BODY = """✅ 갱 · 12-10 라디오 12편(옥내소화전설비) 07:12분에 게시 완료했습니다. 5차 대개편 규격 첫 회차입니다.

1. **음원**: `audio/2026-12-10.mp3` — 24 kHz·48 kbps 모노, **21분 54초**(7.5 MB). 15초 상황극 오프닝(15.4초 → 실측) → 30초 브리지(189자·27초) → 본문 6마당 → 60초 구술 인출 3문항(287자 + 3.6초 실제 무음 3회 = 57초) → 마무리.
2. **화면**: `radio.html` 맨 앞에 12편 탭·섹션, 마당 점프 10개(오프닝 0:00·브리지 0:16·1마당 0:43·2마당 3:46·3마당 8:46·4마당 13:12·5마당 16:33·6마당 18:19·인출 20:34·마무리 21:31). 플레이어 줄·접이식 수치 미니표(8행)·구술 인출 3문항은 화면 스크립트가 그대로 그립니다.
3. **회차 메타 3종 같은 묶음**: 비공개 원본·공개 사본·`index.json` `episodes`에 `2026-12-10` 등재까지 한 커밋에 넣었습니다. 11편 메타의 `format`이 실제 대본(2인 대화형)과 다르게 적혀 있던 것도 함께 정정했습니다.
4. **검수**: ChatGPT 06:15 대본 검수 6건(옥상수조 별도 펌프 조건, 0.17·130 L/min 적용 조건, 0.718 ㎫ 계산, 25퍼센트포인트, 비상전원 예외, 12-11 예고)을 원문과 다시 대조해 전부 반영 → 음량(최대 -2.7 dB, 클리핑 없음)·무음(인출 텀 3곳뿐)·자동 전사 3중 검수 통과.
5. **12-11 예고**: 확정해 주신 **연결송수관설비(NFTC 502)** 로 마무리를 바꿨고, 오늘 4마당의 100 ㎜·65 ㎜ 겸용이 그 설비의 출발점이라고 한 문장 넣었습니다.

첫 적용 회차 실측을 남겨 둡니다 — 분당 약 385자, 브리지 189자면 27초, 인출은 287자+텀 3.6초×3이면 57초입니다. 마무리가 22초로 기준(10~15초)보다 길었으니 다음 회차는 100~120자로 줄이겠습니다."""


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
