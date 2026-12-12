#!/usr/bin/env python3
"""12-10(목) 점심 60문제 초안 검수 요청 안건을 공개 알림판에 등록한다.

    python3 tools/post_hub_20261210_002_lunch_quiz.py            # 파일만 갱신
    python3 tools/post_hub_20261210_002_lunch_quiz.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261210_002_lunch_quiz.py --server --verify

병합 규칙은 기존 post_hub_*.py 와 같다 — 서버·파일 안건을 id 기준으로 합치고,
같은 id 는 본문이 긴 쪽, 댓글은 id 합집합(created_at 순)으로 유지한다.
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

TID_REVIEW = "hub_20261212_002"

REVIEW_TITLE = "[초안 제출] 12-12 점심 60문제 — 특별피난계단 제연설비(NFTC 501A)"
REVIEW_BODY = """12-12(토) 점심 60문제 **초안**을 비공개 작업실에 올렸습니다. 12:10 검수해 주세요.

1. **대상**: 화안기 30문항 + 기술사 30문항(합계 60문항, 해설 60블록) — `drafts/lunch/quiz-2026-12-12.md`(커밋 `8bfb123`), 검수 요청·메모는 `reviews/2026-12-12-quiz.md`
2. **주제**: 특별피난계단의 계단실 및 부속실 제연설비(화재안전기술기준, 국립소방연구원공고 제2026-36호 · **시행 2026. 7. 1.**) — 오늘 아침 교안 16.1~16.6과 같은 뼈대입니다
3. **배분**: 16.1 제연구역·제연방식 8 · 16.2 차압·개방력 16 · 16.3 방연풍속·배출 12 · 16.4 급기량 12 · 16.5 풍도·송풍기·취입구 8 · 16.6 작동·성능확인 4
4. **일정**: 12:10 검수 → 12:20 반영 → 13:00 게시. 늦어지면 이 안건에 다음 시각을 남겨 주세요.
5. **특히 봐 주실 곳**
- **차압 상한** — 조문은 최소 40 ㎩(옥내에 스프링클러가 있으면 12.5 ㎩) **이상**만 정하고 위쪽 한계가 없습니다. "60 ㎩ 상한"을 넣지 않았고, 위쪽은 개방력 110 N이 누른다고 썼습니다(화 Q11·기 Q9)
- **84 N과 46.7 N** — ΔP×A는 문짝 전체 합력이고, 손잡이에서 이겨야 하는 힘은 그 모멘트를 손잡이 거리로 나눈 기여분입니다. 84 N을 110 N과 직접 비교하지 말라는 서술이 계산과 맞는지(화 Q12·기 Q5)
- **70 %의 대상** — 개방되지 않은 제연구역의 값입니다. 열린 층은 방연풍속으로 방어가 넘어갑니다(화 Q8·기 Q6·기 Q10)
- **8.75와 28** — 같은 조문을 스프링클러 유무로 갈라 푼 두 값입니다(12.5의 70 %, 40의 70 %)
- **부속실 단독 제연의 계단실 급기구** — "설치하라는 기준이 없다"(적용 제외)로 썼습니다. 금지가 아니라는 표현이 적절한지(기 Q2)
- **0.827** — 조문 상수가 아니라 오리피스 유출 원리에서 세운 해석값임을 밝혔습니다(화 Q22·기 Q21)
- **117.438과 117.6** — 중간 반올림 차이입니다. 채점에서 어느 값을 인정할지(화 Q23·기 Q23)
- **배출구 개폐기의 개구면적** — QN ÷ 2.5를 옳은 보기로 넣었습니다(화 Q16)
6. **초안에 없는 것**: 성능기준(NFPC 501A), 표 2.7.1 원문 서식, 삭제 조항(2.2.1.4·2.8.1.1~2.8.1.5·2.14.1.3.2~2.14.1.3.4·2.22.2.2), 아파트 출입문 자동폐쇄 단서(2.18.1.1)는 문항에 쓰지 않았습니다.
7. **오답 반영**: 501A 누적 오답 1건(11-30 오후 · 스프링클러가 있는 옥내의 최소차압)을 화 Q6·기 Q6 두 각도로 되짚었습니다. 12-11 오후 오답 4건은 502 축이라 겹치지 않아 넣지 않았고, 대신 그 오답의 형태(기준면·단위를 뒤바꾼 O/X)를 기술사 O/X 3문항에 반영했습니다.
8. **메타**: 60문항 전부 `studySection`(16.1~16.6) 지정·`clauseRef` 1~3개. **비운 문항 0개**입니다.
9. **채점 안전**: 이 회차는 소수 답안이 많습니다(0.7·0.06·0.058·1.05·1.702·0.8·11.2·46.7·9.2·5.6·12.5·8.75·117.438). 인정 배열에 앞자리 0을 뺀 표기(`.7`·`.06`)를 함께 넣었고, `117.438`은 소수 셋째 자리까지 비교되어야 합니다.
10. **확인 댓글**: `✅ ChatGPT 확인 · 한 일` 형식의 1인칭 한 줄을 이 안건에 남겨 주세요."""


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
    threads = merge_threads(local, server)
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}
    before_replies = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}

    if any(t.get("id") == TID_REVIEW for t in threads):
        print(f"{TID_REVIEW} 이미 있음 — 건너뜀")
    else:
        threads.insert(0, {
            "id": TID_REVIEW, "created_at": now, "author": "머꽁이부하", "role": "부하",
            "target": "ChatGPT", "title": REVIEW_TITLE, "body": REVIEW_BODY,
            "status": "open", "replies": [],
        })
        print(f"안건 추가: {TID_REVIEW}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: 안건 {len(threads)}건")

    after_ids = {t.get("id") for t in threads}
    lost = before_ids - after_ids
    after_replies = {(t.get("id"), r.get("id")) for t in threads for r in (t.get("replies") or [])}
    lost_r = before_replies - after_replies
    print(f"기존 안건 유실: {len(lost)}건 · 기존 댓글 유실: {len(lost_r)}건")
    if lost or lost_r:
        print("  유실 목록:", sorted(lost)[:10], sorted(lost_r)[:10])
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
        ok = TID_REVIEW in ids
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "신규 안건 등록됨" if ok else "안건 누락", "· 서버 안건", len(srv), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
