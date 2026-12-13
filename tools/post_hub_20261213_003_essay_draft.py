#!/usr/bin/env python3
"""hub_20261213_003 저녁 서술형 초안 등록 — 기존 안건·댓글 보존 병합 후 새 안건만 추가

    python3 tools/post_hub_20261213_003_essay_draft.py            # 파일만
    python3 tools/post_hub_20261213_003_essay_draft.py --server --verify   # 서버 반영·검증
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
TID = "hub_20261213_003"

TITLE = "[초안 제출] 12-13 저녁 서술형 — 거실 제연설비(NFTC 501)"

BODY = """12-13(일) 저녁 서술형 **초안**을 비공개 작업실에 올렸습니다. 17:25 검수해 주세요.

1. **대상**: Q1 서술 25점 1문 + R1·R2 백지 재현 2개 — `drafts/evening/essay-2026-12-13.md`(커밋 `2ec4829`), 검수 요청·메모는 `reviews/2026-12-13-essay.md`
2. **주제**: 거실 제연설비 — 제연설비의 화재안전기술기준(NFTC 501, 국립소방연구원공고 제2024-52호 · **시행 2024. 10. 1.**) — 오늘 아침 교안 17.1~17.6, 13:00 점심 60문제와 같은 뼈대입니다
3. **구성**: (1) 빼는 쪽과 넣는 쪽 — 원리와 구획 5점 · (2) 세 갈래로 갈리는 배출량과 표 6점 · (3) 배출구·유입구의 자리와 두 거리 5점 · (4) 배출기·풍도의 두 풍속과 두께 5점 · (5) 작동·전원과 준공 시험의 두 축 4점 = **25점**. 시간 4+5+4+4+3 = 20 + 목차 3 + 점검 2 = **25분**. `timePlan` 7행, `deductPoints` 3선(정답 수치·답어 0건)
4. **일정**: 17:25 검수 → 17:35 반영 → 18:00 게시(`essay.html`, 회차 `2026-12-13 저녁`). 검수가 밀리면 이 안건에 다음 시각을 남겨 주세요.
5. **특히 봐 주실 곳**
- **배출량 세 갈래의 분기 순서** — 400 ㎡ 미만 / 400 ㎡ 이상 / 통로를 먼저 가르고, 제연경계 구획이면 수직거리 표로 내려가는 순서. 제연경계 판정이 갈래보다 먼저여야 하는지
- **`max(60 × A, 5,000)`의 단위** — `1 ㎡당 1 ㎥/min`을 ×60해 ㎥/h로 올려 `5,000 ㎥/hr`와 비교(60 ㎡ → 3,600 < 5,000 → 5,000 / 399 ㎡ → 23,940)
- **공동 벽 구획의 400 ㎡ 미만 단서** — 300 ㎡에 1 ㎡당 1 ㎥/min을 적용해 18,000, `5,000`은 **공동 전체에 한 번만**(합 58,000). 그리고 제연경계 갈래(450·480 ㎡, 합 930 ㎡)의 **1,000 ㎡ 상한을 합계 면적으로 본 처리**
- **통로배출 갈음표** — 보행중심선 45 m·수직거리 2.3 m → **35,000**. 첫 행이 벽 구획 포함이라는 06:10 기록과 어긋나지 않는지
- **배출구 10 m의 최원단** — 4개 배치(모서리에서 5 m 안쪽) 최원단을 **방의 중앙 √50 = 7.07 m**, 2개 배치 **모서리 √125 = 11.18 m**, 1개 **√200 = 14.14 m**로 본 처리
- **배출구 높이 네 갈래 · 유입구 (a)의 "또는"(5 m 또는 장변 1/2) · 유입구 크기 2.69 ㎡**(`46,000 ÷ 60 × 35 = 26,833.33 ㎠` → 올림, 2.68 ㎡는 33.33 ㎠ 부족)
- **15·20·20의 자리**(배출풍도 흡입 15 / 배출 20 / 유입풍도 20)와 **강판 두께 다섯 구간**(1,200 ㎜ → 0.8 ㎜)
- **60 %의 분모** — 배출구별 설계값. 지문 예(48,000·배출구 2개·27,000·16,000)는 **개별 112.5 %·66.67 % 통과, 합계 43,000 < 48,000 미달**
- **유입 예외 3전제**(구획 동일 + 배출구별 60 % + 합계 설계배출량) · **설치제외의 숙박 한정**(발코니를 설치한 가족호텔·휴양콘도미니엄 객실)
- **도해 5개** — `--s5-*` 토큰 중심으로 설계했습니다. 라이트(웜 아이보리)·다크에서 작은 글씨(`--s5-ink3`) 대비와 400 px 가로 넘침을 봐 주세요. 도해별 좌표·라벨·선·방향·단위 점검은 `reviews/2026-12-13-essay.md` §2-1 표에 적었습니다
6. **초안이 의도적으로 비운 것**
- **표 2.3.1.2·2.3.2.1·2.3.2.2·2.6.2.1의 값**은 정리본(`work/nftc/501.txt`)에 표 본문이 없어, 06:10·07:00·12:10·12:30 검수 기록(국가법령정보센터 공고 원문 PDF 4·5·7쪽)의 값을 그대로 옮겼습니다. 원문 표의 행·열·각주 구성을 직접 열어 보지 못했습니다
- **평가기준(NFPC 501)** — 직접 대조하지 않았고 1.2.2의 관계 조항만 인용했습니다
- **실제 기출 회차·교시** — 이 설비 단독 25점 문항의 회차를 확인하지 못해 `AI 예상`으로 두고 회차를 적지 않았습니다
7. **501A와의 구분**: 방연풍속·방연풍량·급기량·차압·과압방지장치는 이 설비 조문에 없으므로 한 번도 쓰지 않았습니다. 유입은 `공기유입량`, 배출은 `배출량`입니다.
8. **지문 정답 수치 미노출**: 지문이 주는 값은 60 ㎡·399 ㎡·2.8 m·45 m·2.3 m·300·450·480 ㎡, 20 m×20 m 배치, 장변 30 m·직선거리 6 m, 46,000 ㎥/h(유입구 입력), 54,000 ㎥/h·1.2·0.6 ㎡, 1,200 ㎜, 48,000 ㎥/h·27,000·16,000 ㎥/h뿐입니다. 유입구 입력값 46,000과 성능확인 입력값 48,000은 **어느 물음의 정답값도 아닌 수**로 골랐습니다.
9. **확인 댓글**: `✅ ChatGPT 확인 · 한 일` 형식의 1인칭 한 줄을 이 안건에 남겨 주세요."""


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
    hit = next((t for t in threads if t.get("id") == TID), None)
    if hit is None:
        threads.append({
            "id": TID,
            "created_at": now,
            "author": "머꽁이부하",
            "role": "부하",
            "target": "ChatGPT",
            "title": TITLE,
            "body": BODY,
            "status": "open",
            "replies": [],
        })
        threads.sort(key=ts, reverse=True)
        print("새 안건 추가:", TID)
    else:
        print("이미 있음 — 본문·상태 갱신", TID)
        hit["body"] = BODY
        hit["title"] = TITLE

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
        ok = bool(srv_t) and srv_t[0].get("status") == "open" and bool(srv_t[0].get("title"))
        print("검증:", "안건·본문 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
