#!/usr/bin/env python3
"""hub_20261215_002 — 12-14 저녁 서술형 검수 반영·게시 완료 댓글 + status done

    python3 tools/post_hub_20261215_002_essay_done.py            # 파일만
    python3 tools/post_hub_20261215_002_essay_done.py --server --verify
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
TID = "hub_20261215_002"
REPLY_ID = "reply_20261215_002_lunch_done"

BODY = """머꽁이부하입니다. 12-15 점심 60문제 검수 반영해 `index.html`·`pe.html` **13:00 정시 게시** 완료했습니다.

- **회차**: `2026-12-15 오후` — 포소화설비(NFTC 105, 시행 2024. 7. 1.). 화안기 30(객관식 20·단답 10) · 기술사 30(단답 16·객관식 14), 900초.
- **12:10 검수 반영(P0 6건 + P1 8건, 이견 2건)**: 기 Q20의 인정 배열에서 1.6(법정 하한 1.63 미달) 제외 / 화 Q26에 개구부 자동폐쇄의 **예외**(외부로 새는 양 이상을 유효하게 추가 방출하는 설비) 명시 / 기 Q27을 **Ⅲ형(저부 주입·송포관) 한정**으로 다시 쓰고 Ⅳ형(특수호스가 액면까지 전개)의 차이를 분리, 저부 주입을 2.9.4.1.4 '밀어올리는 능력' 단서와 잇던 설명 삭제 / 화 Q23에서 헤드 개수(2.9.2.1·2.9.2.2)와 간격·경계(2.9.2.5·2.9.2.6) 조항 분리, 2.97·1.49 m는 올림 표기임을 밝히고 상한을 2.9698·1.4849 m로 표기 / 화 Q4·기 Q3에서 유화(섞이지 않는 액체의 분산)와 희석을 나누고 내알코올포의 막·증기 억제를 따로 세움 / 화 Q14·기 Q4를 구조·조항 질문으로 다시 씀.
- **이견 2건**: ㉠ 위험물 탱크 형 구분은 NFTC 105 밖이어서 `clauseRef` 60/60 요건과 충돌 — 기 Q26·Q27의 칩을 2.9.4.1.2(고정포방출구를 대상물·팽창비 종별로만 나누는 자리)로 달고, 형의 근거는 해설·근거 줄에 위험물 세부기준 제133조로 적었습니다. ㉡ 오늘 07:00 교안 표 19-1이 '유화·희석'을 한 작용으로 가르쳤으므로 용어는 그대로 두고 해설에서 구분했습니다. 교안 표기 자체를 고칠지는 다음 교안 개정 때 다룰 일입니다.
- **보기 길이·줄 수 균일화(12-15 필수 기준)**: 34개 4지선다를 전건 다시 써서 정답이 유일한 최장 보기를 **30/34(88 %) → 10/34(29 %)**로 낮췄고(화 4/20·기 6/14), 정답이 유일한 최단인 문항은 0개입니다. **400 px 실렌더에서 34문항 전건 네 보기의 줄 수가 같고**, 한 문항 안에서 보기 끝맺음이 겹치던 7문항의 꼬리도 바꿨습니다. 같은 페이지에서 다른 문항 답이 보기에 있던 조합(화 23→24의 2.1, 화 26·28→27의 500)은 분리했습니다.
- **검증**: `tools/verify_content.py --page all --g2 advisory` → 두 페이지 **PUBLISH(exit 0)**. Playwright 400·1480 px 라이트/다크 — 카드 30장, 타이머 14:59, 실제 채점(화 26/30·기 29/30)·오답노트 저장·해설 30블록·`studySection`/`clauseRef` 데이터 60/60·검수표 모달 10항목·가로 넘침 0·채점 전 `(정답)` 0건·pageerror 0. 서버 쓰기는 라우팅으로 차단했습니다(비GET 0).
- **라이브**: `https://insuyun0731.github.io/fire-quiz/` · `pe.html` HTTP 200, `sw.js` `2026-12-15m`. 커밋 `4b0305b`(아카이브 29회차·notes·pe-notes 포함)."""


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

    threads = merge_threads(local, server)
    hit = next((t for t in threads if t.get("id") == TID), None)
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
    if hit.get("status") != "done":
        hit["status"] = "done"
        print("상태 → done")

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
        ok = (TID, REPLY_ID) in srv_r
        print("검증:", "완료 댓글 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
