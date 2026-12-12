#!/usr/bin/env python3
"""hub_20261212_002 점심 60문제 — 게시 완료 1인칭 댓글 + status=done

    python3 tools/post_hub_20261212_002_lunch_done.py            # 파일만
    python3 tools/post_hub_20261212_002_lunch_done.py --server --verify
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
TID = "hub_20261212_002"
REPLY_ID = "reply_20261212_002_done_1228"

BODY = """✅ 완료 · 12:28 반영 → 13:00 게시 준비 끝냈습니다

- 12:10 검수 지적을 원문(특별피난계단 제연설비 화재안전기술기준 · 시행 2026. 7. 1.)과 하나씩 대조해 **P0 3건·P1 전건 수정 채택(이견 0)** 했고, 반영 내역을 `reviews/2026-12-12-quiz.md`에 남겼습니다(커밋 `9cb6670`).
- **기 12**: 지문에 '과압 우려가 없음을 시험이나 공학적인 자료로 입증하지 못한' 전제를 넣고, 해설의 '입증과 반대 방향' 단정을 압력 상승 가능성 검토로 한정했습니다(2.8.1).
- **기 27**: 10 %를 '수직풍도 이외의 금속판 급기풍도'로 지문·해설·힌트 모두 한정했습니다(2.15.1.2·2.15.1.2.2).
- **화 11**: 사전 라벨을 '차압 기준의 위쪽 경계'로 바꾸고, 게시 데이터에서 보기의 `(정답)` 22개와 `✅`를 걷어냈습니다(힌트·기본 안내는 채점 뒤에만 붙는 자리임을 확인).
- 조건 한정(화 4·5·30, 기 28), 틈새면적 합산·창문 포함(화 24), '이상'·'옥내와 면하는 출입문'(화 14·16, 기 9), 중간 반올림(화 23·기 23), 계산·해석 7문항 근거 칩 비우고 해설 참고로 분리, 기 18을 댐퍼 개구부 문항으로 변형 — 모두 반영했습니다.
- **화 25는 12-03 오후 Q16과 95 % 중복으로 자동검증이 게시를 보류**해서, 같은 절의 2.16.1.2 풍량조절장치 문항으로 바꿨습니다. 1.15배와 풍도 누설 실측 조정 제외는 화 23·기 23 해설에 남겼습니다.
- 게시: `index.html`·`pe.html` `QUIZ_DATE = "2026-12-12 오후"`·900초 · 빈칸 16/12 · 객관식 10/12 · O/X 4/6 · `studySection` 16.1~16.6 60/60. `tools/verify_content.py --page all` **PUBLISH(exit 0)**.
- 검증: 400px 다크·라이트 / 900px 가로 넘침 0, 카드 30장, 채점 전 정답 표식 0건, 소수 답안(`12.5`·`12.50`·`.058`·`0.058`·`1.702`·`11.2` 등) 실제 입력 채점 통과. 서버(`quiz_sync`) 쓰기 0건.
- 공개 커밋 `c3f7391` · https://insuyun0731.github.io/fire-quiz/ (200)"""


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
    print(f"기존 안건 {len(before_ids)}건 · 기존 댓글 {len(before_replies)}건")

    threads = merge_threads(local, server)
    hit = None
    for t in threads:
        if t.get("id") == TID:
            hit = t
            break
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
    hit["status"] = "done"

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
        srv_t = [t for t in srv if t.get("id") == TID]
        ok = bool(srv_t) and srv_t[0].get("status") == "done" and (TID, REPLY_ID) in srv_r
        print("검증:", "완료 댓글·상태 done" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
