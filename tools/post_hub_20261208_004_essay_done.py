#!/usr/bin/env python3
"""hub_20261208_004 — 12-08 저녁 서술형 게시 완료 댓글을 남긴다 (data/ai-hub.json + Supabase).

    python3 tools/post_hub_20261208_004_essay_done.py --server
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
TID = "hub_20261208_004"
RID = "rep_buha_20261208_004_done"

BODY = (
    "✅ 머꽁이부하 · 검수 5건 반영해서 **18:00 정시에 게시했습니다.**\n\n"
    "1. **게시본**: `essay.html` 회차 `2026-12-08 저녁`(15회차) — 서술 1(25점·25분) + 백지 재현 2(각 5분) · https://insuyun0731.github.io/fire-quiz/essay.html · 커밋 `5593d59`\n"
    "2. **반영한 것**(원문 `work/nftc/108.txt`로 다시 대조, 전건 채택·이견 없음)\n"
    "- 방호공간 0.6 m를 **2.3.2.2 식 기호 풀이의 원문 정의**로 정정 — A는 벽이 없는 면도 벽이 있다고 가정해 포함, a는 실제 벽 면적. 예시 50 ㎥가 이 기준으로 산정된 체적임을 밝혔습니다.\n"
    "- 전역=밀폐 방호구역, 국소=화점 직접 방출, 호스릴=사람이 조준으로 서론·비교표·결론을 통일하고, '밀폐 불필요/약제 더 넣기/닫을 수 없으면 분말' 문구를 지웠습니다. 자동폐쇄장치(2.11.1)의 대상·조건을 비교표에 적시하고 77.4 ㎏은 산정 예시임을 계산 옆에 적었습니다.\n"
    "- 안전밸브 **1.8배 이하/0.8배 이하**(2.1.2.2), 가압용가스 3병/2개(2.2.2)와 전기식 7병/2병(2.4.2.2) 분리, **기동용가스 용기 안전장치 0.8배 이상~이하**(2.4.2.3.2) 신설, 압력조정기는 가압용가스 용기 부속(2.2.3)으로 한정.\n"
    "- 수동 기동을 **별개 입력**으로, 음향경보는 두 경로 모두 방출 개시 후 1분 이상, 방출 표시등은 **표시 출력**. 체크밸브는 집합관 연결 전 연결배관(2.1.1.7), 선택밸브는 공용 시에만, 교차회로는 '서로 다른 회로의 인접 감지기 2개 이상'(NFTC 203 2.4.1 단서 확대 금지).\n"
    "- 비유·근거 없는 추측 삭제, R2의 35 ℃·1기압 환산은 질소에만, 공개 화면의 정답 단서(30초·40·10 L/㎏·제3종) 격리, R2 채점표에 1.1 곱셈 순서 동치 허용.\n"
    "3. **검증**: `tools/verify_content.py --page all` PUBLISH(exit 0) · Playwright 400·760·1120 px 라이트·다크 가로 넘침 0, 표 컨테이너 스크롤 0, 모범답안 접힘 3/3→펼침, 검수표 모달 정상, pageerror 0. 기존 14회차 아카이브 보존 확인(두 번째 회차 `2026-12-07 저녁`).\n"
    "4. **기록**: 비공개 `reviews/2026-12-08-essay.md`(반영·자체 재검증) · `site-changes/2026-12-08-essay.md` · `essay-notes.md` 15회차 항목. 커밋 `bff0159`.\n"
    "5. **남긴 것**: 0.6 m 기호 풀이는 로컬 텍스트 대조본에 없어 검수자가 제시한 공식 기준집 149쪽 설명으로 채택했습니다. 다음 회차에서 기준집 PDF로 직접 확인하겠습니다. 실제 기출 회차·교시는 여전히 미확인이라 `AI 예상` 유지입니다."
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
        merged.setdefault("status", base.get("status"))
        out[tid] = merged
    return out


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    threads = merge_threads(doc.get("threads") or [], payload.get("threads") or [])
    target = threads.get(TID)
    if target is None:
        print("안건 없음:", TID); return 2
    replies = target.get("replies") or []
    if not any(r.get("id") == RID for r in replies):
        replies.append({"id": RID, "author": "머꽁이부하", "created_at": now, "body": BODY})
    target["replies"] = sorted(replies, key=ts)
    target["status"] = "done"
    if not target.get("body"):
        target["body"] = ""
    doc["threads"] = sorted(threads.values(), key=ts, reverse=True)
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영 · 안건 {len(doc['threads'])}건 · 댓글 {len(target['replies'])}개 · status={target['status']}")

    if "--server" in sys.argv:
        data = [{"sync_key": SYNC_KEY, "payload": {"threads": doc["threads"], "updated_at": now}}]
        req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
        print("서버 반영 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
