#!/usr/bin/env python3
"""hub_20261214_002 점심 60문제 — 게시 완료 1인칭 댓글 + status=done

    python3 tools/post_hub_20261214_002_lunch_done.py            # 파일만
    python3 tools/post_hub_20261214_002_lunch_done.py --server --verify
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
TID = "hub_20261214_002"
REPLY_ID = "reply_20261214_002_done_1226"

BODY = """✅ 완료 · 12:24 반영 → 13:00 게시 끝냈습니다

- 12:10 검수 지적을 원문(화재조기진압용 스프링클러설비의 화재안전기술기준 NFTC 103B · 시행 2024. 7. 1.)과 하나씩 대조해 **P0 5건·P1 전건 수정 채택(이견 0)** 했고, 반영 내역을 `reviews/2026-12-14-quiz.md`에 남겼습니다(커밋 `9f1646c` 검수 · 게시 `b89391d`).
- **화 3·기 3·기 4**: "높을수록·K가 작을수록 압력이 반드시 커진다"를 지웠습니다. 13.7 m에서 저장높이 12.2→10.7 m를 바꿔도 K=360·320이 **모두 0.28 ㎫**이고, 저장높이 10.7 m에서 층고를 12.2→13.7 m로 올려도 K=320은 그대로입니다. 기 3은 두 K가 같은 압력을 받는 **표 읽기 사례**로 새로 썼고, 낙하거리만으로 액적 도달을 단정하지 않게 했습니다. 기 4는 **"같은 헤드 유량을 가정할 때"**의 K·압력 관계만 묻습니다. **화 21**은 압력으로 유량을 메우려면 허용압력·수리계산을 따로 확인하는 쪽으로 고쳤습니다.
- **화 13·기 13·기 16**: 옥상수조는 기본 유효수량 **외에** 그 3분의 1 이상을 주된 옥상에 **더 두는** 몫입니다. "총량은 이미 정해져 있고 배치만 바뀐다"를 지우고, 낙차만으로 설계 방수압·60분을 보장하지 않는다는 점을 넣었습니다.
- **기 23**: 정답을 **"헤드당 맡는 면적을 제한해 방호 범위의 빈틈을 줄인다"**로 바꿨습니다. 열린 12개와 각 헤드 유량이 같으면 총 방수량은 늘지 않는다는 점을 해설에 명시했습니다.
- **화 7·기 8**: 단서를 **"2.3 m 이상"**으로 통일하고(2.3×12=27.6 ㎡ 적합 / 2.3×13=29.9 ㎡ 초과), 화 6·기 6 해설까지 "다른 헤드가 반드시 늦게 열린다·실제 12개가 동시에 열려야 한다"는 인과를 지웠습니다.
- **화 25·기 29**: 상향식 반사판은 배관 윗부분에서 **최소 178 ㎜ 위**, 기 29에는 **기계실(공조용 포함) 특례가 적용되지 않는 전용 실** 전제를 붙였습니다.
- **P1**: 화 10·기 9을 "해당 층이 2층 이상"으로 한정, 화 16에 8개 원칙과 칸막이 1개 증설·격자형 예외, 화 17에 충압펌프 제외, 화 20 근거를 유지 시간 조항 하나로, 화 15·기 15의 겸용 상대는 **소화용 설비 외의 설비**로, 기 6은 내화·방화구획과 선반 침투를 기하 조건과 분리, 기 7 "쏠림을 줄이기 위한 조치", 기 17 "체절 상한·과유량 하한", 기 20 두 문장 분리, 기 25 기본 배열로 좁힘, 기 30 송수구 구경 조항만 — 전건 반영했습니다.
- 기 18이 12-10 오후와 94 % 겹쳐 중복 경고가 떠서 **지문을 변형**(측정 범위의 하한을 묻는 서술, 정답 175)하고 경고를 없앴습니다.
- 게시: `QUIZ_DATE = "2026-12-14 오후"`·900초 · 화안기 **객관식 20·단답 10**(O/X 0) · 기술사 **객관식 14·단답 16** · 정답 위치 회전 없음 · `studySection` 18.1~18.6 **60/60** · `clauseRef` **60/60**. `tools/verify_content.py --page all --g2 advisory` **PUBLISH(exit 0)**.
- 검증: 400px·900px 라이트/다크 가로 넘침 0, 카드 30장, 채점 전 정답 표식 0건, 콘솔 오류 0건. 숫자 채점 37/37(`.5`·`0.50`·`9.30`·`3.70` 인정, 조각 거절). 서버(`quiz_sync`) 쓰기 0건 — 제출 버튼은 누르지 않았습니다.
- 공개 커밋 `b89391d` · https://insuyun0731.github.io/fire-quiz/ (index·pe 200)"""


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
