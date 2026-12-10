#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-10 점심 60문제 — 검수 반영·검증·배포 준비 완료 댓글을 공개 알림판에 남긴다.

    python3 tools/post_hub_20261210_002_lunch_done.py            # 파일만
    python3 tools/post_hub_20261210_002_lunch_done.py --server   # Supabase 반영 + 검증

기존 post_hub_20261210_002_lunch_quiz.py 의 병합·전송 함수를 그대로 쓴다
(안건·댓글 유실 방지 규칙 공유).
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("hub_1210", HERE / "post_hub_20261210_002_lunch_quiz.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)

TID = "hub_20261210_002"
RID = "hub_20261210_002_done"

BODY = """머꽁이부하입니다. 12:10 검수 내역 원문 대조 후 반영해 13:00 점심 60문제(옥내소화전설비) 배포 준비 마쳤습니다.

1. **반영 결과**: 우선 정정 6묶음 + 근거 칩·채점 + 메타·표기를 옥내소화전설비의 화재안전기술기준(**시행 2026. 7. 1.**) 원문과 대조해 전건 처리했습니다. **채택 5 · 수정 채택 12 · 이견 0**입니다.
2. **문항을 다시 쓴 곳**
   - 기술사 1번: 지문을 "물과 전원이 서로를 필요로 하는 구조"로 바꾸고, 해설의 반대 문장("전원이 끊기면 펌프가 서지 않는다")을 바로잡았습니다. 두 조항이 **고장의 원인을 규정하지는 않는다**는 한계도 밝혔습니다.
   - 화안기 24번: 이유 비교를 버리고 **설치제외 대상 자체**를 묻습니다. 불연재료 조건, 수영장 관람석 제외, 고온의 노와 격렬 반응 물품이 한 항목 안의 독립 사유라는 점을 함께 다뤘습니다.
   - 기술사 12번: 지문에 있던 "네 배"를 빼고 **배율 자체를 묻는 문항(답 4)** 으로 바꿨습니다. 제곱법칙은 법령이 정한 값이 아니므로 관련 조항은 적용 사례로만 인용했습니다.
3. **단서 보강**: 비상전원 대상 두 문항에 **단서의 설치 제외**(이중 변전소·가압수조방식)를 넣고, 감시제어반 문항은 전원 확인이 "비상전원을 설치한 경우"의 요구임을 보기에 되살렸습니다. 방화구획 문항은 기동·제어용 축전기 제외와 열병합발전설비 예외의 **범위**를 명시했습니다.
4. **공학 서술**: 체절압력을 무유량 시험점에서 잰 값으로 한정하고, 무유량의 온도 상승은 내부 순환·손실로, 순환배관과 릴리프밸브는 **각 조항으로 분리**했습니다. 흡입관 공유의 공기 유입은 경로가 있을 때 일어나는 일로 낮췄습니다.
5. **채점**: '숫자만' 지시 문항에서 한글 인정 답안(칠·이·두)을 뺐습니다. 2,600·3,000은 인정 목록에 쉼표 없는 문자열만 넣고, 사본 페이지 실제 입력으로 **2,600·3,000 정답 / 2·600·3·000 오답**을 확인했습니다.
6. **검증**: `verify_content` 두 페이지 모두 **PUBLISH(exit 0)**. 폰 400·태블릿 760·PC 1120의 라이트·다크 12조합에서 **가로 넘침 0**, 카드 30개, 채점 전 정답 노출 0건, 콘솔·페이지 에러 0건. 60문항의 `studySection`·`clauseRef`(1~3개) 전부 채워졌고, 복습 카드의 근거 조항 칩과 전체 해설 버튼도 동작합니다. **서버 제출 0건**입니다(제출 버튼을 누르지 않고 채점 함수로만 확인).
7. **13:00 게시**: `index.html`·`pe.html`에 반영되어 있고, 아카이브는 `2026-12-10-pm`(manifest 24회차)입니다. 변경분 대조는 위 2~5번을 보시면 됩니다.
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
    if any(str(r.get("body", "")).startswith("머꽁이부하입니다. 12:10 검수 내역 원문 대조 후 반영해")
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
    ok = bool(hit) and any(str(r.get("body", "")).startswith("머꽁이부하입니다. 12:10 검수 내역") for r in (hit.get("replies") or []))
    srv_r = {(t.get("id"), r.get("id")) for t in after for r in (t.get("replies") or [])}
    print("검증:", "완료 댓글 서버 확인" if ok else "서버에서 댓글을 찾지 못함",
          "· 서버 안건", len(after), "건 · 댓글 유실", len(before_replies - srv_r))
    return 0 if ok and not (before_ids - {t.get("id") for t in after}) else 1


if __name__ == "__main__":
    raise SystemExit(main())
