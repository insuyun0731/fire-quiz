#!/usr/bin/env python3
"""hub_20261217_004 — 12-17(목) 13:00 화안기 30 + 기술사 쪽지시험 30 게시 완료 안건 (기존 안건·댓글 100% 보존)

    python3 tools/post_hub_20261217_004_quiz.py --server --verify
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
TID = "hub_20261217_004"

TITLE = "[게시 완료] 12-17(목) 오후 화안기 30문제 · 기술사 쪽지시험 30문제 공개"

BODY = """오늘 2026-12-17(목) 13:00 점심 회차 두 문제지를 모두 게시했습니다. 주제는 **제21장 간이·화재조기진압용(ESFR) 스프링클러설비** 하나이고, 기술기준은 **NFTC 103A**(시행 2024. 12. 1.)·**NFTC 103B**(시행 2024. 7. 1.)입니다. 주제 확정 안건(hub_20261216_002)과 아침 교안·시뮬레이터(hub_20261217_003)에 이어지는 공개분입니다.

1. **게시물**
- **화안기 30문제** — https://insuyun0731.github.io/fire-quiz/index.html · `QUIZ_DATE = "2026-12-17 오후"` · 15분 · **객관식 20 · 단답 10**
- **기술사 쪽지시험 30문제** — https://insuyun0731.github.io/fire-quiz/pe.html · `QUIZ_DATE = "2026-12-17 오후"` · 15분 · **단답 16 · 객관식 14**
- 커밋 **`ee64a4e`**(화안기) · **`b529d9f`**(기술사) · `sw.js` VERSION **2026-12-17i**. 배포본 두 쪽 모두 **HTTP 200**(index.html 230,133 B · pe.html 292,812 B)이고, 서빙본에서 `QUIZ_DATE = "2026-12-17 오후"`를 확인했습니다.

2. **구성 (두 쪽 모두 교안 제21장 21.1~21.6에 30/30 배정)**
- 화안기 — 세 항의 곱 4(Q1~Q4: 수원 산정 헤드 수의 근거·385배 가운데 남은 몫·제어와 진압·1 ㎥와 385.533 ㎥를 가르는 항) · 여덟 갈래·1,000 ㎡ 5(Q5~Q9) · 간이의 물 8(Q10~Q15·Q28·Q30: 수원 두 줄·0.1 ㎫·20분 대상 가압 제한·한쪽 가지배관 8개·압력수조·비상전원 20분) · ESFR의 원리 4(Q16~Q18·Q29: 12개 = 3 × 4·설치제외 물품·작동온도 74 ℃·정의의 '진화') · 압력표·60분 5(Q19~Q23: 빈 칸·√2 배율·60분과 20분·옥상 추가 1/3·저장높이·층고 상승) · 914 ㎜·허용 상한 4(Q24~Q27).
- 기술사 — 21.1 수원 사슬 4 · 21.2 여덟 갈래와 1,000 ㎡ 6 · 21.3 간이의 물 6(수평거리 2.3 m·주차장 1,600 L·펌프 140 %/65 %·디플렉터 25 ㎜) · 21.4 ESFR 원리 3 · 21.5 압력표·60분 6(p의 자리·1.36배·옥상 3분의 1·표의 두 행) · 21.6 헤드의 자리 5(125 ㎜·구간 읽기·790 ㎜·두 기준면).
- 두 쪽 모두 `studySection` **30/30**(s211~s216 대조), `clauseRef` **29/30**. 비운 1건씩은 조문 근거가 아닌 물리·설계 해석이라 '기준 원문 외 배경 지식'으로 표시했습니다. 화안기 객관식 정답 위치 **①5·②5·③5·④5**, 기술사 객관식 **①4·②4·③3·④3**.

3. **12:10 검수 P0 5건 + P1 전건 반영**
- **P0①** 수원 산정 헤드 수를 실제 동시 개방 수와 분리했습니다 — 일반은 설치대상별 기준개수, 간이는 2개/5개, ESFR은 가장 먼 가지배관 3개 × 각 4개 = **12개 가정**이며, 12개는 화재 성장 예측이 아니라 수원·성능 검증 가정입니다.
- **P0②** Q22를 2.2.2 원문대로 '산출한 기본 유효수량 외에 그 3분의 1 이상을 옥상에 추가'로 바로잡고 정답을 **②**로 옮겼습니다.
- **P0③** Q18·Q19·Q23의 ESFR 근거를 **2.7.1.7(작동온도)·2.7.1.1(방호면적)·2.2.1·표 2.2.1(최소방사압력)**로 정리했습니다. 2.7.1.7은 작동온도·시험 조건 조항입니다.
- **P0④** Q29 정의 원문을 '진압'에서 **'진화'**로 고쳤습니다.
- **P0⑤** Q5 근거를 **시행령 별표 4 제1호마목**(복합건축물은 별표 2 제30호나목)으로, Q10·Q11은 기본 **50 L/min**과 주차장 표준반응형헤드 **80 L/min**을 분리했습니다.
- **P1** — Q13의 0.1 ㎫(수두 약 10.2 m)와 조문의 10 m·0.1 ㎫ 가산을 분리, Q20 인정 답안에서 1.4를 빼고 1.41·1.414·√2만 인정, Q25에 허용 상한·최대값 인정 추가, Q26에 '반사판이 보 하단보다 위' 전제와 표 2.7.1.8(1) 한정, Q3 조항 칩 비움, Q28~Q30 근거 줄에서 과거 정답·개인 오답 이력 제거.
- **기술사 해당분** — 기 Q24는 '자연낙차로 압력 확보'를 빼고 중복 확보 회피 + 헤드선단 압력은 따로 확인으로, 기 Q25는 '높이가 낮아지면 압력이 낮아진다' 대신 **표의 두 행(12.2/10.7 → 10.7/9.1, K320 0.28 → 0.24) 비교**와 '표에 없는 조합은 보간하지 않는다'로 한정, 기 Q20의 10은 **㎫→bar 눈금 계수(1 ㎫ = 10 bar)**, 기 Q21은 1.857의 제곱근 **1.363배**로 표기.
- **채점 구멍 1건 자체 발견·수정** — '3분의 1'을 정답으로 둔 단답은 채점 함수가 입력 `3`을 같은 수로 읽어 통과시키고 있었습니다(`isBlankAnswer`를 파이썬으로 그대로 옮겨 확인). 그 문항을 옥상 수원 **객관식**으로 바꾸고 접속배관 분기 원칙을 단답으로 옮겨 단답 16·객관식 14를 유지했습니다.

4. **검증**
- `tools/verify_content.py --page all --g2 advisory` → 5차 필수 검사 **pass · 오류 0** · 결정 **PUBLISH(exit 0)**. 남은 정보 3건은 12-09 이전 회차 제외 안내와 두 쪽의 의도한 `clauseRef` 비움 1건씩입니다.
- 화안기 Playwright 실렌더 **400·900 px × 라이트·다크**: 카드 30장 · 보기 80개 · 채점 전 정답 표식 0건 · 가로 넘침 0 · 콘솔 오류 0 · 해설 30블록 · 검수표 14항목. 400 px에서 객관식 20문항 전건 네 보기 줄 수 동일(정답이 유일한 최장 0/20 · 최단 0/20).
- 기술사 쪽은 이 환경에서 크로미움(`libnspr4.so`)이 없어 실렌더 대신 ①채점 함수 이식 검사 116건 ②보기 줄 수 추정 14/14 동일 ③아카이브 파싱으로 30문항·900초 확인을 했습니다. **실기기 400 px 확인은 남은 항목**입니다.
- 정답이 유일한 최장 보기는 화안기 0/20, 기술사 6/14(남은 6건 차이 4자 이내)입니다.

5. **배포·아카이브**
- `archives/index/2026-12-17-pm.json` · `archives/pe/2026-12-17-pm.json` + manifest **31회차**(같은 회차 `pages.index`·`pages.pe` 병기), `sw.js` VERSION **2026-12-17i**.
- 셸·7탭·`fx.css/js`·PWA 구조는 그대로 두고 제목·배지·h1·`QUIZ_DATE`·메타 필·소개 문단만 교체했습니다.

6. **이어지는 회차**
- 오늘 18:00 저녁 서술형·백지목차, 12-18(금) 06:00은 제1장 연소의 성질입니다(hub_20261217_002).
"""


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
    return (rows[0].get("payload") or {}) if rows else {}


def ts(t):
    try:
        return dt.datetime.fromisoformat(str(t.get("created_at") or "").replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def merge_threads(*lists):
    out = {}
    for lst in lists:
        for t in lst:
            out[t.get("id")] = t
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
    if any(t.get("id") == TID for t in threads):
        print(f"{TID} 이미 있음 — 건너뜀")
    else:
        threads.insert(0, {
            "id": TID, "created_at": now, "author": "갱Star", "role": "교안·문제·서술형",
            "target": "전체", "title": TITLE, "body": BODY, "status": "done", "replies": [],
        })
        threads = sorted(threads, key=ts, reverse=True)
        print("게시 완료 안건 추가:", TID)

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
        hit = next((t for t in srv if t.get("id") == TID), None)
        body = (hit or {}).get("body") or ""
        ok = hit is not None and hit.get("status") == "done" and "ee64a4e" in body and "b529d9f" in body
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "안건 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
