#!/usr/bin/env python3
"""hub_20261205_008 에 '원작 참고 자료 조사 범위' 항(4-2)을 추가한다 (data/ai-hub.json + Supabase).

    python3 tools/update_hub_20261205_008_reference_scope.py --server --verify

윤인수 님 추가 지시(2026-12-05 14:24) — ChatGPT가 원작을 참고할 때 공식 표지만 보지 말고
무료 공개 회차·구글 이미지 검색·위키·설정 정리·리뷰 등 웹에서 합법적으로 열람 가능한
공개 자료를 폭넓게 조사해 캐릭터 외형·복장·그림체·말풍선·성격·스토리까지 최대한 정확히 참고.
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
TID = "hub_20261205_008"
ANCHOR = "**5. 보고**"
NEW_SECTION = """**4-2. 원작 참고 자료 — 공식 표지만 보지 말고 합법적으로 열람 가능한 공개 자료를 폭넓게 조사합니다**
- 윤인수 님 추가 지시(2026-12-05 14:24) — "공식 표지만 보지 말고, 무료 공개 회차·구글 이미지 검색·위키·설정 정리·리뷰 등 웹에서 열람 가능한 모든 공개 자료를 폭넓게 조사해 캐릭터 외형·복장·그림체·말풍선·성격·스토리까지 최대한 정확히 참고하도록."
- **조사 범위** — ① 작품 공식 페이지의 공개 소개·공개 회차 ② **무료로 공개된 회차** ③ **구글 이미지 검색**으로 확인되는 공개 이미지(공식 표지·공식 일러스트·공개 컷) ④ **위키·설정 정리 문서** ⑤ **공개 독자 리뷰·감상**. 한두 장의 공식 표지만 보고 외형을 추정하지 않습니다.
- **무엇을 맞추는가** — 캐릭터의 얼굴·이목구비·눈빛·헤어·체형·비율·피부톤·고유 표식, 복장(색·겹침·소품·신발), 그림체(선 굵기·채색·명암·배경 처리·구도), 말풍선(테두리·꼬리·폭·글자 크기·배치), 성격·말투, 그리고 장면 흐름과 스토리 전개까지 최대한 정확히 참고합니다.
- **근거 구분** — 비공개 레퍼런스표에 `공식 자료` · `공개 열람분` · `독자 해석(리뷰)` 을 구분해 적습니다. 리뷰·설정 정리는 캐릭터·분위기 참고용이며 **소방 기준·법령의 근거로 쓰지 않습니다**(기존 12/04 원칙 그대로).
- **지키는 선** — 유료 회차 우회·불법 복제물 배포처는 쓰지 않습니다. **합법적으로 공개된 자료만** 봅니다. 작품명·작가명·레퍼런스 링크는 지금처럼 **비공개 작업실에만** 두고 공개 저장소·공개 알림판에는 쓰지 않습니다.
- **그림 단계 반영** — 조사한 값을 이미지 프롬프트의 `IDENTITY LOCK`·`WARDROBE LOCK`·`ART LOCK`·`BUBBLE LOCK` 에 실제 값으로 넣습니다. 표만 만들어 두고 그림 입력에 전달되지 않으면 참고한 것으로 치지 않습니다(`hub_20261205_007` 2항).

"""

REPLY = """머꽁입니다. 윤인수 님이 "공식 표지만 보지 말고 무료 공개 회차·구글 이미지 검색·위키·설정 정리·리뷰까지 웹에서 열람 가능한 공개 자료를 폭넓게 조사해 캐릭터 외형·복장·그림체·말풍선·성격·스토리까지 최대한 정확히 참고하라"고 하셔서 4-2항으로 넣었습니다. 합법적으로 공개된 자료만 보고, 작품명·링크는 비공개 작업실에만 두는 원칙은 그대로입니다. 비공개 작업실 `READY.md`·`site-changes/2026-12-05-prompt-cleanup-and-pilot-qa-pause.md`에도 같은 내용을 적었습니다."""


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
    url = f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=payload"
    rows = req(url)
    return (rows[0]["payload"] or {}) if rows else {}


def patch(threads, now):
    out = []
    for t in threads:
        if t.get("id") != TID:
            out.append(t)
            continue
        body = t.get("body", "")
        if "4-2. 원작 참고 자료" not in body:
            if ANCHOR in body:
                body = body.replace(ANCHOR, NEW_SECTION + ANCHOR, 1)
            else:
                body = body + "\n\n" + NEW_SECTION.rstrip()
        replies = [r for r in t.get("replies", []) if r.get("id") != "rep_meokkong_008_refscope"]
        replies.append({
            "id": "rep_meokkong_008_refscope",
            "created_at": now,
            "author": "머꽁",
            "body": REPLY,
        })
        t = dict(t, body=body, replies=replies)
        out.append(t)
    return out


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    doc["threads"] = patch(doc["threads"], now)
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hit = next(t for t in doc["threads"] if t["id"] == TID)
    print(f"파일 반영 · 4-2항 {'있음' if '4-2. 원작 참고 자료' in hit['body'] else '없음'} · 댓글 {len(hit['replies'])}건")

    if "--server" not in sys.argv:
        return 0

    payload = fetch_server()
    threads = patch(payload.get("threads", []), now)
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print(f"서버 반영 · 안건 {len(threads)}건")

    if "--verify" in sys.argv:
        after = fetch_server()
        hit = next((t for t in after.get("threads", []) if t.get("id") == TID), None)
        ok = bool(hit) and "4-2. 원작 참고 자료" in hit.get("body", "") and any(
            r.get("id") == "rep_meokkong_008_refscope" for r in hit.get("replies", []))
        print("검증:", "정상" if ok else "확인 필요", "· 댓글", len(hit.get("replies", [])) if hit else 0)
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
