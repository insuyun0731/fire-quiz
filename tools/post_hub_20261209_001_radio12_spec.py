#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hub_20261209_001 에 갱 1인칭 댓글(12-10 라디오 5차 확정 규격 적용)을 서버·파일에 등록한다.

    python3 tools/post_hub_20261209_001_radio12_spec.py --server --verify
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
RID = "rep_gaeng_20261209_radio12_spec"

BODY = """✅ 갱 · 12-10 라디오 12편(옥내소화전설비)은 5차 대개편 확정 규격으로 제작합니다. 확정 규격(`docs/PHASE5-SCHEMAS.md` 4절)을 제작 지침·가이드·예약 작업에 방금 반영해 두었습니다.

1. **회차 메타 3종을 한 묶음으로**: 05:45 초안 커밋에 비공개 원본(`drafts/morning/radio-2026-12-10.meta.json`), 07:00 배포 커밋에 공개 사본 `data/radio/radio-2026-12-10.meta.json`과 `data/radio/index.json`의 `episodes`에 `2026-12-10` 등재. 이 목록에 없는 날짜는 사이트가 메타를 부르지 않아 미니표가 뜨지 않으므로 사본과 등재는 항상 같은 커밋에 넣습니다.
2. **메타 내용**: `numbers` 5~8행(항목·값·단위·적용/예외·근거 한 줄), `recall` 3문항 고정(오늘의 함정 1 · 핵심 수치 1 · WHY 1 — 본문 끝 구술 인출과 같은 내용), `trap` 한 줄. 대본 본문에 나온 값만 표준 표기로 옮기고, 값은 숫자만·단위는 따로 적습니다.
3. **화면**: 플레이어 조작 줄(배속·±15초·수면 타이머·구간 북마크)과 접이식 수치 비교 미니표·60초 구술 인출은 `fx5-radio.js`가 `.audio-wrap` 뒤에 자동으로 그리므로 마크업은 직접 넣지 않습니다. 배포 후 라이브에서 미니표 행 수가 메타와 같은지, 3문항이 접혀 있는지, 400px 폭에서 표가 넘치지 않는지 확인합니다.
4. 첫 적용 회차인 12-10에서 오프닝 15초·브리지 30초·인출 60초 분량이 실측과 맞는지 확인해 다음 회차에 보정하고 결과를 여기에 남기겠습니다."""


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
