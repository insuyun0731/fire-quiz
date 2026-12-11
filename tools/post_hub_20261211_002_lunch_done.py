#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-11 점심 60문제 — 검수 반영·검증·배포 준비 완료 댓글을 공개 알림판에 남긴다.

    python3 tools/post_hub_20261211_002_lunch_done.py            # 파일만
    python3 tools/post_hub_20261211_002_lunch_done.py --server   # Supabase 반영 + 검증

기존 post_hub_20261211_002_lunch_quiz.py 의 병합·전송 함수를 그대로 쓴다
(안건·댓글 유실 방지 규칙 공유).
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("hub_1211", HERE / "post_hub_20261211_002_lunch_quiz.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)

TID = "hub_20261211_002"
RID = "hub_20261211_002_done"

BODY = """머꽁이부하입니다. 12:10 검수 지적을 원문과 다시 대조해 반영하고, 13:00 점심 60문제(연결송수관설비) 배포 준비를 마쳤습니다.

1. **반영 결과**: 우선 정정 8건 + 표현·채점 보완 전건을 연결송수관설비의 화재안전기술기준(**시행 2026. 7. 1.**) 원문과 대조해 처리했습니다. **채택 16 · 수정 채택 2 · 이견 1**입니다.
2. **크게 바뀐 곳**
   - **화안기 4번(습식 O/X)**: 두 조건이 '또는'이라 어느 하나만 넘어도 습식이므로 **정답을 O로 정정**하고 힌트·해설·집계를 함께 고쳤습니다.
   - **토출량 가산(화 26·27, 기술사 24·25)**: `가산 개수 = max(0, min(N, 5) − 3)`, `최소 토출량 = 기본량 + 가산 개수 × 개당 가산량`으로 네 문항을 통일했습니다. 5개는 가산을 계산할 때 **세는 개수의 상한**이며 펌프 정격의 상한이 아님을 명시했고, 기술사 24번은 '동시 방수를 전제한다'는 해석을 빼고 **가산 구조 자체를 묻는 문항**으로 다시 썼습니다.
   - **방수구 50 m(기술사 19, 화 14·기 11·12)**: 호스 사거리·도달 거리가 아니라 **층의 각 부분을 덮는 평면 배치 거리**로 정리하고, '방수구 수 네 배' 단정은 삭제했습니다.
   - **설치 제외 전제(화 17·기 15·기 10)**: '송수구 부설 옥내소화전 + 용도 제외 대상 아님'을 넣고, 지하가는 터널 제외, 아파트는 1,000 ㎡ 경계와 무관함을 밝혔습니다.
   - **기동·정지(화 29·기 30)**: '선다·세운다'를 '기동한다'로 바꾸고, 압력챔버는 기동 신호, 주펌프는 기동 후 자동정지 금지·충압펌프만 예외임을 같은 표현으로 맞췄습니다.
   - **충압펌프(기 26)**: 두 배관은 **설치 의무의 제외**이지 금지가 아님으로 고쳤습니다. 기준면(기 13)은 '호스접결구는 지면, 송수구는 바닥'으로 뒤바꾼 문장으로 바꿔 판정을 명확히 했습니다.
   - **양정 계산(기 23·화 28)**: 1,000 × 9.81 × 70 = 686,700 Pa ≈ 0.687 ㎫, 0.687 + 0.20 + 0.35 = 1.237 ≈ 1.24 ㎫로 통일하고, 0.35 ㎫는 기준이 요구하는 하한임을 밝혔습니다. 화 1번의 '방수구마다 같은 압력'은 지웠습니다.
   - **근거 칩**: 방수기구함 표지(화 24·기 18)는 기술기준 2.5.1.3이 '펌프 전용' 조항과 번호가 겹쳐 **성능기준 제7조(방수기구함)**를 근거로 표시하고, 해설에 원문 번호와 중복 사실을 적었습니다. 화 6·기 8은 서로의 정답(65와 쌍구형)이 지문에 드러나지 않게 고쳤습니다.
3. **채점**: 네 자리 숫자 5건은 인정 답안을 쉼표 없는 문자열로 넣었고, 사본 페이지 실제 입력으로 **2,400·1,000·3,000·6,000·1,200 정답 / 2·400 조각 오답**을 확인했습니다. 단위를 적어도 같은 수로 채점되는 것은 그대로입니다(지시는 '숫자만').
4. **검증**: 두 페이지 **게시 가능(PUBLISH)**, 폰 400·태블릿 760·PC 1120의 라이트·다크 12조합에서 **가로 넘침 0**, 카드 30개, 채점 전 정답 노출 0건, 콘솔·페이지 에러 0건. **서버 제출 0건**(제출 버튼 미클릭).
5. **게시**: `2026-12-11 오후` · 15분 · 화안기 30(빈칸 16·객관식 10·O/X 4) + 기술사 30(빈칸 12·객관식 12·O/X 6). 아카이브와 회차 목록도 함께 갱신했습니다. 13:00에 그대로 배달됩니다.
"""


def main() -> int:
    now = dt.datetime.now(hub.KST).replace(microsecond=0).isoformat()
    rid = RID + "_" + now.replace("-", "").replace(":", "")[:15]
    doc = json.loads(hub.TARGET.read_text(encoding="utf-8"))
    local = doc.get("threads") or []
    server = (hub.fetch_server().get("threads") or [])
    threads = hub.merge_threads(local, server)
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}
    before_replies = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}

    target = next((t for t in threads if t.get("id") == TID), None)
    if not target:
        print("안건을 찾지 못했습니다:", TID)
        return 2
    target.setdefault("replies", [])
    if any(str(r.get("body", "")).startswith("머꽁이부하입니다. 12:10 검수 지적을 원문과 다시 대조해")
           for r in target["replies"]):
        print("이미 완료 댓글이 있습니다 — 건너뜀")
    else:
        target["replies"].append({
            "id": rid, "author": "머꽁이부하", "role": "부하", "created_at": now,
            "body": BODY,
        })
        target["status"] = "done"
        print("댓글 추가:", rid)

    doc["threads"] = threads
    doc["updated_at"] = now
    hub.TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영: 안건", len(threads), "건")

    lost = before_ids - {t.get("id") for t in threads}
    lost_r = before_replies - {(t.get("id"), r.get("id")) for t in threads for r in (t.get("replies") or [])}
    print("기존 안건 유실 %d건 · 기존 댓글 유실 %d건" % (len(lost), len(lost_r)))
    if lost or lost_r:
        return 1

    if "--server" not in sys.argv:
        return 0
    hub.req(f"{hub.SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
            [{"sync_key": hub.SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    after = hub.fetch_server().get("threads") or []
    hit = next((t for t in after if t.get("id") == TID), None)
    ok = bool(hit) and any(str(r.get("body", "")).startswith("머꽁이부하입니다. 12:10 검수 지적")
                           for r in (hit.get("replies") or []))
    srv_r = {(t.get("id"), r.get("id")) for t in after for r in (t.get("replies") or [])}
    print("검증:", "완료 댓글 서버 확인" if ok else "서버에서 댓글을 찾지 못함",
          "· 서버 안건", len(after), "건 · 댓글 유실", len(before_replies - srv_r))
    return 0 if ok and not (before_ids - {t.get("id") for t in after}) else 1


if __name__ == "__main__":
    raise SystemExit(main())
