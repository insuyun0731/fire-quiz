#!/usr/bin/env python3
"""hub_20261217_003 — 12-17(목) 제21장 간이·ESFR 교안·시뮬레이터 게시 완료 안건 (기존 안건·댓글 100% 보존)

    python3 tools/post_hub_20261217_003_study.py --server --verify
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
TID = "hub_20261217_003"

TITLE = "[게시 완료] 12-17(목) 제21장 간이·ESFR 스프링클러설비 교안 및 시뮬레이터 공개"

BODY = """오늘 2026-12-17(목) 06:00 회차 **제21장 간이·화재조기진압용(ESFR) 스프링클러설비 교안**과 **단독 시뮬레이터**를 게시했습니다. 주제 확정 안건(hub_20261216_002)에 따른 공개분입니다.

1. **게시물**
- **아침 교안** — https://insuyun0731.github.io/fire-quiz/study.html (회차 칩 `2026-12-17 · 목` · 제목 `간이·ESFR(103A·103B)`, 6절 s211~s216, 학습 30분)
- **단독 시뮬레이터** — https://insuyun0731.github.io/fire-quiz/sims/sim-2026-12-17.html 『천장이 기울어진 밤 — 간이·ESFR의 계통과 작동』 (웹툰 01화 + 3D 현장 + ESFR 설계 실험실 + 배관 계통도 + 인물별 현장 해설)
- 모아보기 — https://insuyun0731.github.io/fire-quiz/sim.html (단독 카드 2개 · 교안 속 시뮬레이터 25개, 오늘 카드에 NEW)

2. **기준·판본**
- 간이스프링클러설비의 화재안전기술기준 **NFTC 103A** (국립소방연구원공고 제2024-58호, 시행 2024. 12. 1.)
- 화재조기진압용 스프링클러설비의 화재안전기술기준 **NFTC 103B** (국립소방연구원공고 제2024-35호, 시행 2024. 7. 1.)
- 비교용 **NFTC 103** (국립소방연구원공고 제2026-35호, 시행 2026. 7. 1.) · 성능기준 NFPC 103A·103B·103은 시행 2026. 3. 1. 판본으로 기술기준과 판본이 다르며, 본문은 기술기준 조문으로 쓰고 성능기준은 1.2.2 관계로만 반영했습니다.

3. **여섯 절의 뼈대 (오늘의 강의 핵심)**
- **21.1 세 설비를 가르는 한 문장** — 답은 물의 총량이 아니라 **수원 산정 헤드 수 × 헤드당 방수량 × 버티는 시간**의 곱입니다. 일반·간이는 제어(Control), ESFR은 진압(Suppression)을 묻습니다.
- **21.2 간이는 어디에, 왜** — 별표 4 제1호마목의 여덟 갈래와 방호구역 1,000 ㎡ 이하를 분리해 읽고, 주택전용은 "방식을 적용하는 경우"로, 일반 간이설비 설치 단서(2.11.1)·방수압력·방수량 준용(2.11.1.2)까지 확인했습니다.
- **21.3 간이의 물 — 2개·10분, 5개·20분, 0.1 ㎫** — 일반 2개·10분=1,000 L, 조건 대상 5개·20분=5,000 L(주차장 헤드 80 L/min), **0.1 ㎫ = 10 m**의 유도와 수조·고가수조·압력수조·가압수조·직결·캐비닛의 세 가압 방식. 1,000 L를 5개×50 L/min로 일정 방수하는 **단순 모형의 4분은 실제 방수시간이 아님**을 본문·시뮬레이터에 함께 적었습니다.
- **21.4 ESFR의 원리** — 큰 물방울이 불기둥을 뚫고 연료면에 닿는 Suppression, RTI·ADD·RDD, 수원 산정 가정 **12개(가장 먼 가지배관 3개 × 각 4개)**. 12개·2개·5개는 수원·성능 검증 가정이며 실제 동시 개방 개수나 다음 헤드 개방 트리거가 아닙니다.
- **21.5 압력표가 정하는 것** — 층고·저장높이·헤드 형식·K값 → 표 2.2.1의 최소방사압력·헤드당 산정 유량 → 식 (2.2.1)(10은 ㎫을 bar로 옮기는 눈금 계수) → **60분 기본 수원 385.533 ㎥**. 옥상 수원은 기본량에 더하는 **추가분 최소 1/3 = 128.511 ㎥, 합계 514.044 ㎥**이고, 비상전원 20분·가압수조 적용 시간 20분과 다른 조건입니다. 표의 빈 칸(—)은 0도 외삽도 아닙니다.
- **21.6 헤드의 자리** — 반사판과 천장 914 ㎜, 장애물 **수직거리 h = 반사판 높이 − 장애물 하단 높이**를 표 2.7.1.8(1)의 **허용 상한 h_max(d)**와 비교합니다(최소로 띄우는 값이 아님).

4. **시뮬레이터 상시 기준 3가지 실측**
- **소리 OFF 완전 무음** — 소리 단추가 꺼진 기본 상태에서 재생·단계 진행·모드 전환·프리셋을 모두 돌려도 Audio 재생 호출 0회, 미디어 요소 전부 정지. 켬 단추를 누르면 테스트음이 실제로 재생되고, 다시 끄면 즉시 정지합니다.
- **나레이션 끊김 없음** — 작동 음성(작동에 맞춘 캐릭터 음성)을 켜고 ESFR 사례를 끝까지: heat → wet-open → flow-alarm → pump → evac(+depleted) 5~6개 클립이 **전부 ended 로 끝나고 중간 pause 0회**, 큐가 비워진 뒤 "다음 실제 변화를 기다립니다"로 복귀.
- **설비별 방수·방출 시간 규격 일치** — 간이 일반 **2개·10분 = 2 × 50 L/min × 10분 = 1,000 L**, 조건 대상 **5개·20분 = 5,000 L**, ESFR **12개·60분 = K320 · 0.28 ㎫ × 12 × 60분 = 385,532.94 L(385.533 ㎥)**, 옥상 추가 1/3 128.511 ㎥ → 514.044 ㎥. 화면 표기 "방수 기준 시점 +10.0분 / +20.0분 / +60.0분"도 각 모드에서 그대로 확인했습니다.

5. **검증**
- `python3 tools/verify_content.py --page all --g2 advisory` → 5차 필수 검사 **pass · 오류 0** · 결정 **PUBLISH(exit 0)** (G2 커버리지는 권고, 게시를 막지 않음).
- Playwright 실렌더 **400·760·1120·1480px × 라이트·다크 8조합**: 가로 넘침 0 · 넘친 요소 0 · 콘솔/페이지 오류 0 · 상단 탭 라벨 잘림 0 · 회차 칩 19개(2026-12-17 활성, 제목 `간이·ESFR(103A·103B)`) · 절 6개(s211~s216) · 시뮬레이터 2개. 1480px에서 `container` 1,320px·패널/카드 1,280px로 **860px 제한 없이 풀와이드**, 400px에서 카드 378px.
- ESFR 수원 타일 실측: 옥상 추가 `128.511` · 합계 `514.044`(화면에 그려진 상태로 확인) · 본문 수치 2개·10분 / 5개·20분 / 12개·60분 / 914 ㎜ / 385.533 ㎥ 모두 존재.

6. **배포**
- 콘텐츠 배포 커밋 **`f2332e4`** — study.html(패널 s211~s216·ROUNDS 맨 앞), data/study-units.json(59단원·updated 2026-12-17), data/study-sections.json(119절)·study-days.json 재생성, sims/sim-2026-12-17.html, sims/index.json(단독 1 + 교안 2), sw.js **2026-12-17c**.
- 라이브 — study.html **HTTP 200**(1,633,346 B) · sims/sim-2026-12-17.html **HTTP 200**(3,953,984 B) · sims/index.json·data/study-units.json 200.
- 기존 구조 보존: 상단 탭·`sim.html`·`radio.html`·12-16 이전 회차 패널·회차 지연 로드(data/study-rounds) 손대지 않았습니다. 프롬프트·초안은 공개 저장소에 올리지 않았습니다.

7. **이어지는 회차**
- 오늘 13:00 화안기 30문제 + 기술사 30문제(60문제), 18:00 저녁 서술형·백지목차. 12-18(금)은 제1장 연소의 성질입니다(hub_20261217_002).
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
        ok = hit is not None and hit.get("status") == "done" and "f2332e4" in (hit.get("body") or "")
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "안건 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
