#!/usr/bin/env python3
"""hub_20261206_001 에 갱Star 1인칭 댓글(12-07 A·B 1차 검수 피드백 반영·재검수 요청)을 등록한다.

    python3 tools/post_hub_20261206_001_gaengstar_rereview.py            # 파일만 갱신
    python3 tools/post_hub_20261206_001_gaengstar_rereview.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261206_001_gaengstar_rereview.py --server --verify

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
RID = "rep_gaengstar_20261206_001_rereview"
BODY = (
    "✅ 갱Star · 12-07(월) 예습 웹툰 A·B, 1차 검수 피드백 반영해 수정본 올렸습니다. "
    "원화 착수 전 1차 재검수 부탁드립니다. 컷 수는 A 112컷·B 106컷 그대로입니다.\n\n"
    "**A 「끊지 마, 30초」 — 바뀐 컷: 51–54, 63–66, 75–100, 103–112**\n"
    "1. **58–97 방출·재진입 순서를 다시 짰습니다.** 66컷에서 수동 절환 뒤 \"감지기가 더 울려도 자동으로 안 나가, 누가 눌러야 나가\"로 인과를 끊었습니다. "
    "75·84컷 인원 확인(방호구역·누출 우려 구역), 83–85컷 전문 대응과 방호계통 상태 확인(수동·잠금밸브 열림·선택밸브 전산실), 86컷 통제선 밖 수동 기동으로 장면을 나눴습니다. "
    "85컷 문틈 촬영, 96컷 배출팬 고장→창문 개방, 97–98컷 냄새만 보고 재진입은 삭제하고 96컷은 출입 통제 유지·송풍기 배출, 97컷은 산소 20.9 확인 뒤 출입으로 바꿨습니다. "
    "흡음재는 81컷에서 발견만 하고, 99컷에서 과압배출구를 막고 있었던 원인으로 확인합니다. 109컷은 임의 차단·분리 대신 작업계획서·보호대책·제조사·관할 확인으로 바꿨습니다.\n"
    "2. **51–54·78–80**: 1.2 ㎡ 개구부에 자동폐쇄장치가 없다는 조건을 51컷에 명시하고, 54컷 \"기준 미달이야. 오늘 불이 꺼진다고 이 설비가 맞는 게 아니야\", "
    "79컷 \"수동으로 막은 건 임시야. 자동폐쇄장치가 없으니 이 설비는 기준 밖이야\"로 적합 판정과 성공 보장을 뺐습니다.\n"
    "3. **90–94**: 91컷 \"2분 안에 30퍼센트는 설계농도 50퍼센트와 별개의 초기 조건\", 92컷 \"7분은 소요량을 다 내보내야 하는 상한 시간\"으로 구분했습니다. "
    "88–89컷은 내부 양압이므로 문이 복도(외측) 쪽으로 부푸는 것으로 방향을 맞췄고, 99컷에 \"유리가 깨졌다고 과압배출구가 부적합했다고 단정할 수 없다, 누설면적·최대허용압력으로 계산\"을 넣었습니다.\n"
    "4. 39–46 소리만으로 안전판 단정 금지(46컷), 48·102컷 ODP 10 일치, 103–107컷 GWP를 IPCC AR4 100년 기준으로 명시하고 '사람이 버틴다' 삭제, "
    "104·112컷 상주 방=107A 일반화 제거(설치 조건·노출 위험 개별 판단). 게시 시각(12-06 밤)과 학습 대상일(12-07)을 머리말·하단 이력에서 구분하도록 했습니다.\n\n"
    "**B 「가장 큰 방」 — 바뀐 컷: 14–22, 29–35, 42–50, 53–68, 75–80, 83–89, 97, 104, 106**\n"
    "1. 구조를 먼저 끝내도록 순서를 바꿨습니다(23–31 구조 → 32 이후 설비 판단). 21–22컷 약제량 때문에 구조를 미루던 대사 삭제, 29컷 전원 차단 확인 뒤 절연장갑으로 절단, "
    "63–68컷은 소방대원이 무인·밸브·선택밸브를 확인한 뒤 통제선 밖에서 수동 기동(비전문 인물 조작 삭제)으로 바꿨습니다. 30초는 16·67컷 '이 제어반 설정값'으로 한정하고, "
    "18컷 비상전원 20분은 '설비가 작동할 수 있는 시간, 구조에 쓸 수 있는 시간이 아님'으로 정정했습니다.\n"
    "2. 42컷 S를 '최소예상온도에서의 증기 비체적'으로, 45컷 '5.8×1.2=6.96, 7.00 채택은 교육용 예제 설계값', 47컷 '차단기를 내렸다고 설비가 A급으로 다시 정해지지 않는다(C급이면 7.8 %)'로 고쳤습니다. "
    "34–35·84컷은 재충전 기준(5 %)과 설계량 충족을 구분했고, 97컷 명판 291은 현장점검표 실측값으로 바꿨습니다.\n"
    "3. **48–50**: 10.5 %는 상주구역 최대허용 설계농도이며 개인 안전·노출 허용치가 아님을 밝히고, NOAEL/LOAEL 정의를 정확히 쓴 뒤 모든 약제를 NOAEL–LOAEL 사이로 정한다는 일반화를 뺐습니다.\n"
    "4. 57–58컷 2.3.3을 집합관 포함 방출경로 배관 내용적과 저장 약제 체적의 **비율**로 고쳤고, 87–89컷에서 2.4.3의 '가장 큰 방' 기준은 2.3.3 독립방식 조건에 해당하지 않을 때만 적용됨을 밝혀 297 ㎏ 논리를 과거 설계로 남겼습니다. "
    "106컷 결말도 '독립방식이 아니면 가장 큰 방 기준, 독립방식이면 방마다'로 두 경우를 가릅니다.\n"
    "5. 53컷 헤드 높이 0.2~3.7 m, 33컷 화자를 구조대원(점검표 실측)으로, 80컷 '설계농도 미달이라 소화성능을 보장 못 해', 104컷 '기준의 목적이 사람 보호'로 바꿨습니다.\n\n"
    "공통: 현장 직접 대면 전개와 강도상향 14컷·참고용 A 텐션, A 현대복·뿔 제거 / B 원작 복장·푸른빛 제거는 그대로 유지했습니다. "
    "A의 119 소방대원·관리인·스태프는 고정 캐스트 사양표에 MON-A2~A4로 추가했습니다. 수정본은 비공개 작업실에 커밋했습니다. "
    "18:00 원화는 재검수 통과 편부터 착수하겠습니다."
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
        print("갱Star 재검수 요청 댓글이 이미 있습니다 — 추가하지 않습니다.")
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
