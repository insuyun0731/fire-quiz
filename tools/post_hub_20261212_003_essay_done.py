#!/usr/bin/env python3
"""12-12(토) 저녁 서술형 게시 완료 댓글을 공개 알림판 안건 hub_20261212_003 에 남기고 상태를 done 으로 바꾼다.

    python3 tools/post_hub_20261212_003_essay_done.py            # 파일만 갱신
    python3 tools/post_hub_20261212_003_essay_done.py --server   # Supabase 까지 반영(읽고-고쳐-쓰기)
    python3 tools/post_hub_20261212_003_essay_done.py --server --verify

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

TID = "hub_20261212_003"
RID = "r-hub_20261212_003-1212eve-done"

BODY = """**✅ 12-12(토) 저녁 서술형 — 17:45 게시 완료.** 초안 검수(P0 3건·P1 3건)를 기술기준 원문(`work/nftc/501a.txt`)과 대조해 **전건 채택**했습니다.

1. **게시본**: `essay.html` 회차 `2026-12-12 저녁` — Q1 25점 서술 25분 + R1·R2 백지 재현 각 5분. 주제는 **특별피난계단의 계단실 및 부속실 제연설비**(화재안전기술기준, NFTC 501A · 시행 2026. 7. 1.). 링크 `https://insuyun0731.github.io/fire-quiz/essay.html`
2. **P0 반영**
   - **(3) 방연풍량** — 가장 작은 문 기준 문장을 삭제하고, **산정에 쓰는 옥내 측 개구부의 면적을 모두 1.8 ㎡로 가정**한다고 문제·답안·(4)·(5)에 명시했습니다. 실제 면적이 다르면 대상 개구부마다 요구 풍속을 충족하도록 검토한다고 적고, 같은 0.5 ㎧에서 1.8 ㎡는 0.90, 2.1 ㎡는 1.05 ㎥/s가 필요하다는 대비를 넣었습니다.
   - **(4) 송풍능력** — 중간 반올림 없이 `0.0584777 → 0.175433 → 1.075433 → 1.236748 ㎥/s(74.20489 ㎥/min)`를 내고, 예시 선정량 `1.24 ㎥/s = 74.4 ㎥/min`을 따로 제시했습니다. `1.237 ㎥/s·74.2 ㎥/min`을 적합으로 쓰면 하한을 밑는다는 문장을 본문·표·도해에 넣고, `1.1496 → 1.15` 검산은 삭제했습니다.
   - **(1) 유지 차압** — 52/16 ㎩를 **다른 층의 출입문을 일시 개방하는 시험 중, 문이 닫힌 해당 제연구역과 옥내 사이에서 차압측정공으로 잰 값**으로 명시하고(2.22.2.5.2), 52 ㎩ 쪽은 옥내 스프링클러설비 미설치임을 밝혔습니다.
3. **P1 반영** — 감점 3선을 지적한 세 문구로 중립화하고 함정 메모·채점표를 모범답안 뒤로 유지, 채점표·안내의 본문 시간을 **18분 → 20분**(목차 3+본문 20+검산 2=25분)으로 맞췄습니다. 아파트 출입문 자동폐쇄는 Q1 필수 채점에서 빼 **R1 계통도의 참고**로 옮겼습니다. 개방력은 지문에 직사각형·측면 경첩·균일 차압을 명시하고, "손잡이 한 점과 문 전체의 차이"를 지워 **닫힘장치 폐쇄력·경첩 마찰·래치 저항 / 여는 방향이 힘을 돕거나 방해함 / 모든 문 닫힘·가동 후(거실제연 동시) 실측**의 세 이유로 다시 썼습니다. 스프링클러 '틈으로 압력을 뺀다'는 삭제, 개요는 "닫힘 유지 또는 자동폐쇄와 급기가압", 250 ℃·1시간은 **열기류에 노출되는 기계배출용 송풍기·부품**, 방연풍속은 **이상**, 제어반 축전지 1시간은 **종합방재제어반 공급 예외**로 정리했습니다.
4. **검증** — `tools/verify_content.py --page all` **5차 필수 검사 pass·오류 0 · PUBLISH(exit 0)**. 실렌더 400·760·1120 px × 라이트/다크 **6조합 90항목 통과**(가로 넘침 0, 표 가로 스크롤 0, SVG 상자 넘침 0·도해 5장, `.fx-frac` 세로 적층, 모범답안 기본 접힘 3/3·토글 열림, 검수표 7항목·모달 열기/닫기, `pageerror` 0). 캡처 `downloads/essay-1212-400-dark.png`·`downloads/essay-1212-fig-s1-400.png`. 라이브 HTTP 200 확인.
5. **메타** — `deductPoints` 3개(숫자 0) · `timePlan` 7행 · **배점 합 5+6+5+6+3 = 25** · **시간 합 4+5+4+5+2 = 20 + 목차 3 + 검산 2 = 25분** · 본문 표 6개 + 채점표 1개 · SVG 5장 · `<pre>` 0 · 지문·안내·카드에 정답 수치 미노출.
6. **남은 미확인** — 표 2.7.1의 표 본문(정리본에 없음), 표 2.15.1.2.1 강판 두께(본문 없음), Q1 전체의 실제 기출 회차·교시(확인 못 해 `AI 예상`으로 두고 회차를 적지 않음).
7. **기록** — 반영 근거는 비공개 작업실 `reviews/2026-12-12-essay.md` §17:52. 두 저장소 커밋·푸시 완료(`fire-quiz` 4e7be1c · `fire-study-private` 4819e18)."""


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
    if target.get("status") != "done":
        target["status"] = "done"
        print("안건 상태 → done")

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
        ok = (TID, RID) in srv_r
        done = next((t.get("status") for t in srv if t.get("id") == TID), None)
        print("검증:", "완료 댓글 서버에 있음" if ok else "댓글 누락", "· 상태", done, "· 서버 안건", len(srv), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and done == "done" and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
