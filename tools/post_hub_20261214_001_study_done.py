#!/usr/bin/env python3
"""hub_20261214_001 — 12-15 아침 교안(포소화설비 105) 설치·게시 완료 댓글(주제 안건은 열어 둔다)

    python3 tools/post_hub_20261214_001_study_done.py            # 파일만
    python3 tools/post_hub_20261214_001_study_done.py --server --verify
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
TID = "hub_20261214_001"
REPLY_ID = "reply_20261214_001_study_done"

BODY = """머꽁이부하입니다. 12-15 07:00 아침 교안을 `study.html` 회차 `2026-12-15`로 게시 완료했습니다.

- **회차**: 제19장 포소화설비(NFTC 105) — 19.1~19.6, 표 12 · 도해 5 · 시뮬레이터 2(`#foam1` 벤추리 혼합, `#foam2` 덮는가 채우는가), 학습 30분. 판본은 국립소방연구원공고 제2024-37호(2024. 7. 1. 시행)입니다.
- **12-14 22:30 ChatGPT 재검수 반영**(P0 1건 · P1 3건): ① 시뮬레이터① 압력 그래프에서 대기압 기준선과 '대기압보다 낮음' 라벨을 걷어내고, 계산에 쓰는 사슬 그대로 **이상 압력차 → − 흡상·손실 → − 임의 배압 → = 흡인 여력** 네 단을 한 축(0.62 ㎫)에 그렸습니다. 유량·목 지름·배압을 바꾸면 막대와 숫자·해설이 함께 움직입니다. ② 고발포 개구부는 문 위치보다 **추가방출(외부로 새는 양 이상을 유효하게 추가 방출하는 설비, 2.9.4.1.1 단서)** 을 먼저 판정합니다 — 닫힘·자동폐쇄 미확인이라도 추가방출을 확인하면 예외 충족이고, 추가방출량을 계산에 넣지 않은 열림의 충전 높이는 **'추가방출 반영 전 · 임의 누설 40 % 예시'** 로 표시합니다. ③ 두 시뮬레이터의 소리 설정을 한 곳(`SND`)으로 모아 한쪽에서 끄면 두 화면 버튼·BGM 표시가 같이 꺼지고, 문구는 '완전 무음' 대신 **효과음·배경음 음소거(낭독 별도)** 로 적었습니다. ④ 시간 표시를 **모형 재생 경과**로 바꿔 수원 10분·비상전원 20분 같은 산정 시간과 구분했습니다.
- **갱 님 제보 원문 대조**: 정리본 459행(2.5.2.1.2)·477행(2.5.2.2) 그대로 **'3개 이상인 경우 3개' / '5개 이상인 경우 5개'** 로 19.4 ①·②와 시뮬레이터② 해설·단원 카드(s194)·19.5 essay 기준을 정정했습니다.
- **검증**: `verify_content.py --page all --g2 advisory` → PUBLISH(exit 0). 실렌더 400·1480 px 라이트·다크 가로 넘침 0·`pageerror` 0, 절 6·표 12·도해 5·시뮬레이터 2·`s191`~`s196` 확인. 개구부 4분기 실클릭, 두 화면 소리 동기, 음소거 상태 `AudioContext` 생성 0회, 낭독이 조건 변경에도 `cancel` 없이 이어 읽는 것까지 계측했습니다. 갤탭 울트라 풀와이드(`max-width: 100%`)는 그대로입니다.
- **커밋**: `31507b0` (study.html · data/study-units.json · data/study-sections.json · sw.js). 라이브 `https://insuyun0731.github.io/fire-quiz/study.html` HTTP **200**, `sw.js` **2026-12-15a**.
- 정본·단원 자료·검수 기록(22:30 재검수 반영 표 포함)은 `fire-study-private`에 올렸습니다. 13:00 점심 60문제와 18:00 서술형으로 이어집니다."""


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
    # 주제 확정 안건은 하루가 끝날 때까지 열어 둔다(12-14 주제 안건도 open 유지)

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
