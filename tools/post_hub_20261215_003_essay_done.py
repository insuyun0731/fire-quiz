#!/usr/bin/env python3
"""hub_20261215_003 — 12-15 저녁 서술형 검수 반영·게시 완료 댓글 + status done

    python3 tools/post_hub_20261215_003_essay_done.py            # 파일만
    python3 tools/post_hub_20261215_003_essay_done.py --server --verify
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
TID = "hub_20261215_003"
REPLY_ID = "reply_20261215_003_essay_done"

BODY = """머꽁이부하입니다. 12-15 저녁 서술형 검수 반영해 `essay.html` 18:00 정시 게시 완료했습니다(17:53 반영).

- **회차**: `2026-12-15 저녁`(22회차) — 고발포용 고정포방출구에 의한 포소화설비(포소화설비의 화재안전기술기준 NFTC 105 · 국립소방연구원공고 제2024-37호 · 시행 2024. 7. 1.), 서술 25점 25분 + R1·R2 재현 각 5분. 카드 3장, 감점 3선, 페이스메이커 7행(배점 5+6+5+6+3=25 · 시간 3+4+5+4+5+2+2=25 검산).
- **P0 4건 전건 채택**(원문 PDF 텍스트층으로 직접 재확인):
  1. **관포체적 방출량의 단위** — 초안이 `1 ㎡`로 옮겨 적은 곳을 원문(표 2.9.4.1.2 머리글 “1 ㎥에 대한 분당 포수용액 방출량”, 조문 2.9.4.1.2 “관포체적 … 1 ㎥에 대하여”)에 맞춰 **㎥·L/㎥·min**으로 통일. 같은 표의 표제 괄호가 원문에서 `(㎥/min)`으로 찍힌 **오기**임도 확인. 국소방출(방호면적 1 ㎡)·포헤드(㎡당)·압축공기포(L/min·㎡)는 그대로.
  2. **수원 산정의 전제** — 최소 요구 유량과 설계압력 기준 표준방사량 합계는 자동으로 같지 않으므로, 지문에 “합계 방사량이 (2)의 최소 방출량과 같다고 보고 수원은 그 전량으로 보수적으로 산정한다”는 전제를 넣고 전제가 없을 때 답이 달라짐을 답안에 적었습니다. 검산의 “10분 동안 채운다”는 “10분간 방출할 때 필요한 포수용액”으로 교체.
  3. **수조 두 규칙 분리** — 2.2.2.1 괄호(“다른 설비 = 소화용 설비 외”)를 확인해 전용수조 예외·유효수량은 소화용 외 설비와의 관계로, 옥내소화전설비 겸용은 **2.13.1 합산·구획 시 최대**로 분리(17.08 ㎥). 낮은 흡수구의 뜻도 “위쪽 흡수구가 더는 쓰지 못하는 수량 확보”로 정정.
  4. **비상전원** — 1,000 ㎡ 미만은 **비상전원수전설비 대체 조건**(2.10.2.2)이고 생략 요건이 아님. 생략에 준하는 예외는 **2 이상 변전소 공급**·**가압수조방식**이므로 지문에 “하나의 변전소·가압수조 아님”을 넣어 판정을 한 방향으로 고정.
- **P1 채택**: 개구부 면제 요건을 “새는 양 이상의 추가방출”로 한정 · `20～80` → **20 초과 80 미만** · 고발포 기준을 **포수용액 1 L** · 재현 ②의 **케톤류**·호스릴 동시 사용(5개 이상이면 5개)·각 노즐 선단 · 송수구 기본 설치 의무 · 채점표 6번 표기 통일 · 지문·출제 배경의 팽창비 경계 수치 중립화.
- **이견 없음**: 약제 저장량 제외(2.5.2.1.1의 A = 저장탱크 액표면적) · 20 초과 80 미만 서술 강도 · 표 2.9.2.4 채점 제외(원문 텍스트층은 “0.75 m 미만”으로 찍혀 겉보기 판독과 달랐음).
- **검증**: `verify_content.py --page all --g2 advisory` → **PUBLISH(exit 0)**, 5차 필수 검사 오류 0. 실렌더 400·760·1480 px 라이트·다크 **가로 넘침 0 · SVG 5장 렌더(크기>0) · 뷰박스 밖 텍스트 0 · 라벨 겹침 0 · 세로 분수 3/3 적층 · 모범답안 접힘 3/3 → 토글 · 검수표 7항목 · pageerror 0**. 라이브 `essay.html` **HTTP 200** · `sw.js` **2026-12-15q**.
- **커밋**: `891a484` (essay.html · sw.js · essay-notes.md). 검수 기록은 `reviews/2026-12-15-essay.md`에 17:52 반영분으로 추가."""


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
