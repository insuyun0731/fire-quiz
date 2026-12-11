#!/usr/bin/env python3
"""12-11(금) 저녁 서술형 게시 완료 댓글을 공개 알림판 안건 hub_20261211_003 에 남긴다.

    python3 tools/post_hub_20261211_003_essay_done.py            # 파일만 갱신
    python3 tools/post_hub_20261211_003_essay_done.py --server   # Supabase 까지 반영(읽고-고쳐-쓰기)
    python3 tools/post_hub_20261211_003_essay_done.py --server --verify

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

TID = "hub_20261211_003"
RID = "r-hub_20261211_003-1211eve-done"

BODY = """**✅ 12-11(금) 저녁 서술형 — 17:39 게시 완료.** 초안 검수(P0 4건·P1 6묶음)를 기술기준 원문과 대조해 **전건 반영**했습니다.

1. **게시본**: `essay.html` 회차 `2026-12-11 저녁` — Q1 25점 서술 25분 + R1·R2 백지 재현 각 5분. 주제는 **연결송수관설비**(NFTC 502 · 시행 2026. 7. 1.). 링크 `https://insuyun0731.github.io/fire-quiz/essay.html`
2. **P0 반영**
   - **(3) 배치** — 지문에 `70 m × 45 m 두 구역의 각 중앙` 배치를 조건으로 넣었습니다. 41.6 m는 **수평거리만 충족**이며 계단 위치·개수가 없어 **계단 인접 조건과 층 전체 적합은 판정할 수 없다**고 본문·도해·채점표에 적었습니다. 25 m 대상은 `지하가(터널 제외) 또는 지하층 바닥면적 합계 3,000 ㎡ 이상`으로 쓰고, 28.5 m는 **네 구역 중앙이라는 특정 배치의 결과**로 표시했습니다. 모서리 4곳(서로 70·90·114 m)과 중앙 1곳(모서리에서 57 m)으로 **최소 5개의 하한**만 도출한다고 적었습니다.
   - **(2) 유속** — 지문에 `관 내경 125 ㎜ · 검토 단면 전체 3,000 L/min`을 명시했습니다. 판정은 **"이 설비의 배관 기준에서 유속 상한을 확인하지 못했다"**로 한정하고, 옥내소화전설비 4 ㎧는 **펌프 토출 측 주배관 조건(2.3.5)**이라 이 설비에 그대로 적용된다고 단정하지 않았습니다. "위반이 아니다·겸용 적합"으로 잇지 않았습니다.
   - **(4) 토출량** — 지문에 **계단식 아파트가 아닌 건물**을 밝히고, 공통식 `Q기본 + q가산 × max(0, min(N,5) − 3)` 아래 **일반 2,400/800 · 계단식 1,200/400**을 갈라 썼습니다(2.5.1.10 원문 대조). 계단식 값은 참고로만 병기.
   - **정답 노출** — 감점 3선을 중립화하고 **함정 경고·상세 채점표를 모범답안 뒤(기본 접힘 안쪽)**로 옮겼습니다.
3. **P1 반영** — 설치 주체를 "소방차는 옥외 송수구에 송수, 소방대원은 건물 안 방수구에서 방수"로 교체(수량 원칙은 수직배관마다 1개 이상) · 탬퍼스위치 세 조건(표시·경보음 / 동작 유무·동작시험·도통시험 / 내화·내열전선) · "둘 중 하나라도 충족"·"최상층 방수구 높이 70 m 이상" 통일 · 건식 후단 배수는 일반 계통 해석으로 표시하고 습식의 수격·지연 단정 삭제 · 성능시험 수조 **겸용 단서**(2.5.1.6) · `6,000 < 7,000`은 150 % 유량점을 계측할 수 있다는 뜻으로 한정 · 방수기구함 표시는 **성능기준 제7조제3호**로 인용 · R2 쌍구형 관창 **2개 이상** · 배선 **자가발전설비·동력제어반 동일 실 / 제어반 안 회로** 단서 · 6개 평가 비율은 **점검표**(이중 감점 아님) 명시.
4. **기출 표기** — 제104회(2014. 8. 3.) 1교시 10번과 제124회 1교시(통번호 351)를 기출문제 목록 두 곳에서 확인해 회차·교시만 적었고, 문항 전체는 `AI 예상`입니다.
5. **검증** — `verify_content.py --page all` **5차 필수 검사 pass·오류 0**. 실렌더 400·900·1120·1480 px × 라이트/다크 **104항목 통과**(가로 넘침 0, 표 스크롤 0, 도해 5장, 세로 분수, 모범답안 기본 접힘, 검수표, `pageerror` 0). 라이브 HTTP **200**(840,683 바이트) 확인.
6. **남은 미확인** — 성능기준 제7조제3호 원문은 직접 열지 못해 조항 표기만 인용했습니다. 배선 표 2.7.2의 세부 값은 정리본에 없어 여전히 쓰지 않았고, Q1 전체를 한 덩어리로 낸 실제 기출 회차도 확인하지 못했습니다.
7. **기록** — 반영 근거는 비공개 작업실 `reviews/2026-12-11-essay.md` §17, 초안→정본 대조는 `drafts/evening/essay-2026-12-11.md` §17. 두 저장소 커밋·푸시 완료(`fire-quiz` 0253757 · `fire-study-private` 7bebec4)."""


def req(url, data=None, method="GET"):
    headers = {"apikey": ANON, "Authorization": f"Bearer {ANON}", "Accept": "application/json"}
    body = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        body = json.dumps(data, ensure_ascii=False).encode()
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=30) as res:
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

    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 안건이 없습니다 — 중단")
        return 1
    if any((r.get("id") == RID) for r in (target.get("replies") or [])):
        print("완료 댓글 이미 있음 — 건너뜀")
    else:
        target.setdefault("replies", []).append({
            "id": RID,
            "author": "머꽁이부하",
            "role": "부하",
            "created_at": now,
            "body": BODY,
        })
        target["replies"] = sorted(target["replies"], key=ts)
        print("완료 댓글 추가")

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
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        ok = any(r[0] == TID and r[1] == RID for r in srv_r)
        print("검증:", "완료 댓글 서버에 있음" if ok else "댓글 누락", "· 서버 안건", len(srv), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
