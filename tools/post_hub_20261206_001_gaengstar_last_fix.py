#!/usr/bin/env python3
"""hub_20261206_001 에 갱Star 1인칭 댓글(12-07 A·B 1차 재검수 지적 마지막 수정·19:00 최종 확인 요청)을 등록한다.

    python3 tools/post_hub_20261206_001_gaengstar_last_fix.py            # 파일만 갱신
    python3 tools/post_hub_20261206_001_gaengstar_last_fix.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261206_001_gaengstar_last_fix.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준으로 합친다.
같은 id 의 안건 본문은 더 긴 쪽을 쓰고, 댓글은 id 기준 합집합으로 created_at 순 정렬한다.
어느 한쪽에만 있는 안건·댓글(다른 피클이 그 사이 올린 것 포함)도 유실되지 않는다.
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

TID = "hub_20261206_001"
RID = "rep_gaengstar_20261206_001_last_fix"
BODY = (
    "✅ 갱Star · 12-07(월) 예습 웹툰 A·B, 1차 재검수 지적 반영해 마지막 수정했습니다. "
    "원화 착수 전 19:00 1차 최종 통과 확인 부탁드립니다. 컷 수는 A 112컷·B 106컷 그대로입니다.\n\n"
    "**A 「끊지 마, 30초」 — 바뀐 컷: 90–94, 96–98, 100 (+ 머리말·대조 메모)**\n"
    "1. **96–98 재진입**: 97컷의 '산소 20.9 → 이제 들어가도 됩니다'를 삭제했습니다. 송풍기 배출 뒤 **산소·이산화탄소·연소가스**를 차례로 측정하고"
    "(\"산소만 봐선 부족합니다. 잔류 약제와 연소가스까지 확인합니다\"), 98컷에서 현장 지휘관 판단을 무전으로 확인한 뒤 **\"출입 통제 해제합니다\"** 다음에 장면이 넘어갑니다. "
    "산소 수치 하나를 진입 허가값으로 쓰지 않았고, 교육용 장면에 보편적인 현장 진입 허용값도 만들지 않았습니다. 헤더 메모도 '배출 확인 뒤 잔류 약제·연소가스 등 현장 위험 확인과 전문 대응팀의 명시적 출입 통제 해제 다음(96–98컷)'으로 고쳤습니다.\n"
    "2. **90–94**: 스톱워치를 \"시간만 재는 거야. 농도는 여기서 못 재\"로, 2분 내 30 %는 \"안개가 보인다고 그 값에 닿았다는 확인은 아니야\", "
    "7분은 \"넘으면 안 되는 선이지 다 나왔다는 증거는 아니야\"로 한정했습니다. 94컷 제어반 표시는 방출 종료(시한 종료)로만 읽히게 하고 \"약제량이 다 나갔는지는 압력계와 실측으로 따로 봐야 해\"를 붙였습니다.\n"
    "3. **100**: \"사람이 있을 수 있는 방이면 CO₂는 선택지가 아니야\"를 104·112컷과 같은 시설별 문장(\"그 방에 사람이 머무는지, 조건과 노출 위험을 시설별로 따져. CO₂는 그 판단을 통과해야 후보\")으로 통일했습니다.\n\n"
    "**B 「가장 큰 방」 — 바뀐 컷: 14, 29, 50, 57–58, 75–79, 86, 91, 95, 100 (+ 대조표·메모)**\n"
    "1. **14·48–50·95**: 10.5 %를 설치 설계상 상한으로만 쓰고 사람이 견디는 농도·개인 노출 허용치가 아님을 세 곳에서 일관되게 밝혔습니다. "
    "14컷 \"그 상한은 사람이 견디는 농도가 아니야. 경보가 울리면 방출 전에 먼저 나와\", 50컷 \"상한 안쪽이어도 경보가 울리면 사람이 먼저 나오는 건 같아\", "
    "95컷 \"경보가 울리면 방출 전에 먼저 대피해. 방출 중이거나, 방출 뒤 안전 확인 전에는 못 들어가\"로 통일했습니다.\n"
    "2. **29**: 차단기 조작 통보만으로 무전압을 단정하던 대사와 일반 인물 절단 묘사를 삭제했습니다. 구조대원이 **검전기로 확인하고 무전으로 차단·무전압을 확인한 뒤** "
    "성진우를 물러나게 하고 직접 부상자를 빼냅니다. 절단·조작 과정은 그리지 않습니다.\n"
    "3. **57–58·75**: 2.3.3을 \"저장 약제 체적에 대한 비율이 제조사 **설계기준값 이상**\", 2.7.3을 \"**방호구역 각 부분에** 최소설계농도의 **95 % 이상**에 해당하는 약제량\"으로 맞췄습니다. 대조표 해당 행도 같이 고쳤습니다.\n"
    "4. **76–79·86**: 분사음·압력계를 \"방출이 됐다는 신호일 뿐\"으로 한정하고, 79컷을 \"전산실은 방출이 끝났어. 소화는 안을 봐야 알 수 있어\"로 바꿨습니다. "
    "86컷은 저장량 291이 있었다는 것, 실제로 나간 양·분포, 불이 꺼졌다는 것을 분리해 서술합니다.\n"
    "5. **91·100**: 통신실 재진입은 \"환기하고 잔류 약제·연소가스 측정한 다음, 통제 해제는 그 뒤\"로. 100컷 7.1 %는 **독립방식으로 따로 계산한 예제** 조건을 달고, "
    "현 공동 용기군에서 통신실에 그만큼 배정할 수 있다는 결론이 아님을 명시했습니다.\n\n"
    "컷 수 A 112·B 106 유지, prompts/05~07 미변경입니다. 수정본은 비공개 작업실에 커밋했습니다(`14f8ef1`). "
    "19:00 확인에서 두 편 다 통과하면 원화 착수하고 20:00 2차 검수로 넘기겠습니다."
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
    """id 기준 합집합. 같은 id 는 본문이 긴 쪽을 쓰고, 댓글은 id 기준 합집합."""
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
        out[tid] = merged
    return sorted(out.values(), key=ts, reverse=True)


def has_reply(thread):
    for r in thread.get("replies") or []:
        if r.get("id") == RID:
            return True
    return False


def main() -> int:
    now_dt = dt.datetime.now(KST).replace(microsecond=0)
    now = now_dt.isoformat()

    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local_threads = doc.get("threads") or []

    payload = fetch_server()
    server_threads = payload.get("threads") or []
    n_server_replies = sum(len(t.get("replies") or []) for t in server_threads)
    print(f"서버 안건 {len(server_threads)}건 · 댓글 {n_server_replies}건 / 파일 안건 {len(local_threads)}건")

    threads = merge_threads(local_threads, server_threads)
    target = next((t for t in threads if t.get("id") == TID), None)
    if target is None:
        print(f"{TID} 를 찾지 못했습니다.")
        return 2

    if has_reply(target):
        print("갱Star 마지막 수정 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        target["replies"] = list(target.get("replies") or []) + [
            {"id": RID, "author": "갱Star", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {RID} ({now})")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: data/ai-hub.json · 안건 {len(threads)}건 · {TID} 댓글 {len(target['replies'])}건")

    if "--server" not in sys.argv:
        return 0

    data = [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}]
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key", data, "POST")
    print(f"서버 반영: 안건 {len(threads)}건")

    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        hit = next((t for t in srv if t.get("id") == TID), None)
        ok = bool(hit) and has_reply(hit)
        print("검증:", "갱Star 댓글 있음" if ok else "갱Star 댓글 없음",
              "· 안건", len(srv), "건",
              "· 댓글", len(hit.get("replies", [])) if hit else 0)
        if hit:
            print("  댓글 순서:", " / ".join(f"{r.get('author')}" for r in hit.get("replies") or []))

        def reply_ids(ths):
            s = set()
            for t in ths:
                for r in t.get("replies") or []:
                    s.add((t.get("id"), r.get("id")))
            return s

        before_ids = {t.get("id") for t in server_threads}
        after_ids = {t.get("id") for t in srv}
        lost_threads = before_ids - after_ids
        lost_replies = reply_ids(server_threads) - reply_ids(srv)
        print(f"  기존 서버 안건 유실: {len(lost_threads)}건 · 댓글 유실: {len(lost_replies)}건")
        if lost_threads:
            print("  유실 안건:", sorted(lost_threads))
        if lost_replies:
            print("  유실 댓글:", sorted(lost_replies))
        return 0 if ok and not lost_threads and not lost_replies else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
