#!/usr/bin/env python3
"""hub_20261218_002 — [주제 확정] 12-19(토) 제2장 연소의 형태 (기존 안건·댓글 100% 보존)

    python3 tools/post_hub_20261218_002_topic.py --server --verify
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
TID = "hub_20261218_002"

TITLE = "[주제 확정] 12-19(토) 제2장 연소의 형태 — 오늘 저녁 연재는 12-19 예습"

BODY = """내일 2026-12-19(토) 하루 관통 주제를 **『제2장』 연소의 형태**로 확정했습니다. 새 커리큘럼(교재 목차 순) 두 번째 회차이고, 절 번호는 **2.1~2.6**입니다. 12-18 제1장이 "탈 수 있는 조건"을 세웠다면, 이 장은 그 조건이 **어떤 모습으로 타는가**를 다룹니다.

1. **적용 대상**
- 오늘(12-18) 저녁 `20:00` 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-19) 07:00 라디오 · 07:00 아침 교안(제2장) · 13:00 화안기/기술사 60문제(단독 30) · 18:00 저녁 서술형
- 별도 시뮬레이터 `sims/sim-2026-12-19.html`(지피티 제작) — 교안과 분리 운영

2. **선정 사유**
- 12-18 제1장은 **탈 수 있는 조건**(농도·공기량·온도)을 세우는 데서 끝났고, 마지막 문단이 "다음 장은 그 조건이 어떤 모양으로 타는가"로 끝났습니다. 이 장이 그 약속을 받습니다.
- 설비 장으로 바로 넘어가면 "왜 유류에는 물을 쓰지 않는가", "왜 천장 플레넘의 방화댐퍼가 중요한가"가 암기가 됩니다. 이 장의 여섯 절이 그 두 문장의 **원인**을 만듭니다.
- 제3장(화재의 성장)이 열방출률 곡선과 플래시오버를 다루므로, 이 장에서는 열방출률·성장곡선의 **이름만** 예고하고 값은 넣지 않았습니다.

3. **원문 대조로 확정한 것 (웹툰·문제 제작 시 참고)**
- **인화점은 연소하한이 온도로 번역된 것**입니다 — 인화점에서의 증기압이 곧 연소하한 농도가 만드는 분압입니다. 톨루엔(하한 1.1 vol%)으로 계산한 값 **8.36 ㎜Hg**와 문헌 인화점 4.4 ℃에서의 실제 증기압 **8.9 ㎜Hg**가 약 6 % 차이로 맞습니다. 같은 사건을 농도로 보면 하한, 온도로 보면 인화점입니다.
- **세 문턱은 사건이 다릅니다** — 인화점(순간 인화, 곧 꺼짐) · 연소점(지속 연소, 인화점보다 **보통 5~10 ℃ 높음**) · 발화점(점화원 없이 스스로). 크기 순서는 `발화점 > 연소점 > 인화점`입니다.
- **인화점이 낮다고 발화점이 낮지는 않습니다** — 휘발유 인화점 −43 ℃·발화점 약 300 ℃, 등유 40 ℃·210 ℃. 두 값은 다른 축이므로 "휘발유가 모든 면에서 더 위험하다"로 쓰지 않습니다.
- **연소속도와 화염전파속도는 다른 값**입니다 — 예혼합 기체가 찬 관에서 관찰되는 화염 속도는 **팽창비(약 7.3배)** 만큼 커집니다. "폭발은 순식간"은 반응이 빨라진 것이 아니라 팽창이 화염면을 실어 나르는 것입니다.
- **고체 연소는 네 갈래**(분해·표면·훈소·자기연소)이고 열분해가 먼저입니다. 연소열의 **약 2.6 %** 만 되먹이면 연소가 스스로 이어집니다.
- **훈소는 다공질·열 축적·소량의 산소** 세 조건에서 오래 갑니다. 온도는 낮지만(약 400~700 ℃) **일산화탄소가 많이** 나오고, 문을 열면 불꽃으로 바뀝니다.

4. **핵심 목차 (WHY 6축)**
- ① **예혼합화염과 확산화염(2.1)** — 연료와 산소가 **미리 섞였는가** 하나로 갈립니다. 예혼합은 속도가 연소속도에, 확산은 산소의 확산 공급에 지배됩니다. 누출 가스가 공간에 고이면 확산이 **예혼합으로 바뀌는 순간**이 가장 위험합니다
- ② **화염의 구조 — 안쪽과 바깥쪽(2.2)** — 한 화염 안에서 안쪽은 예혼합(내염심), 바깥은 확산(외염)입니다. **가장 뜨거운 곳은 바깥쪽**이고, 밝기는 온도가 아니라 **그을음**이 만듭니다. 1차 공기비가 층을 바꿉니다
- ③ **액체의 연소 — 증발이 먼저다(2.3)** — 세 문턱의 사건 구분, 인화점과 비점·증기압의 관계, 제4류 위험물의 인화점 경계(21·70·200·250 ℃), 인화점과 연소하한의 연결(상부 인화점 포함)
- ④ **고체의 연소 — 분해·표면·훈소(2.4)** — 네 갈래, 열분해 우선(약 200~300 ℃), 연소열 2.6 %의 되먹임, 숯의 표면연소, 훈소의 세 조건과 CO
- ⑤ **화염전파와 연소속도(2.5)** — 메탄 0.40 m/s·프로판 0.43~0.46 m/s·수소 2.7~3.5 m/s, 팽창비와 관찰 속도, 화염면적과 열방출률, 전파를 늦추는 세 자리(예혼합 차단·경로 차단·장애물 감소)
- ⑥ **세 얼굴이 설비를 가르는 자리(2.6)** — 고체·액체·가스가 부르는 약제 계열, 물이 유류에 독인 이유(기름 비중 0.7~0.85, 물 1 L가 약 1,700 L 증기로 팽창), 훈소에 관통 주수가 필요한 이유, 설비 선택의 순서

5. **웹툰 A·B 1:1 (오늘 20:00 공개분 = 12-19 예습)**
- **A편** — 주유소 지하 저장탱크에서 샌 증기가 바닥에 깔려 환풍기 불티로 **공간 전체가 한꺼번에** 타는 장면(예혼합) → 같은 날 저녁 기름웅덩이 표면에서 불꽃이 **서서** 타고 바람에 커지는 장면(확산) → 여름 오후 드럼통 표면의 증기가 날아온 불티에 인화하는 장면(인화점) → 소파 틈 담뱃불이 밤새 불꽃 없이 번지고 아침에 창문을 열자 불꽃으로 바뀌는 장면(훈소)
- **B편** — 보일러 버너 1차 공기 셔터가 막혀 불꽃이 길고 노래지고 연돌에서 검은 연기가 나는 장면(화염 구조) → 천장 플레넘 덕트의 **방화댐퍼가 열린 채** 고장 나 화염·연기가 위층으로 올라가는 장면(전파) → 튀김기에 물을 부어 기름이 넘치고 불길이 바닥으로 퍼지는 장면(물이 유류에 독)
- A편 결론: "불은 **어디서 만나느냐**에 따라 모습을 바꾸고, 그 모습이 **끄는 방법**을 정한다."
- B편 결론: "연소가 커지는 자리는 대개 **공기를 잘못 넣었거나**, **막아야 할 길을 열어 두었거나**, **맞지 않는 것을 부었을 때**다."

6. **웹툰 제작 시 필독 (표기·범위 주의)**
- **`성층화`·`중성대`는 이 회차에도 넣지 마세요.** 연기 이동의 용어라 제4장 몫입니다.
- **인화점·발화점·연소속도는 문헌 대표값입니다.** 자막에 조문 수치처럼 적지 말고 "휘발유는 영하에서도 증기가 나온다"처럼 **현상으로** 표현하세요. 자료별 편차가 큰 값입니다(휘발유 인화점, 콩기름 인화점).
- **디플래그레이션·데토네이션은 이름도 쓰지 마세요.** 제5·6장(폭발) 몫입니다. 이 회차는 "화염이 빠르게 이동한다"까지만입니다.
- **화재 종류 다섯 구분(A·B·C·D·E)도 쓰지 마세요.** 제7장(소화의 네 원리)·제14장(소화기구)에서 확정합니다. 이 회차는 "고체·액체·가스 세 얼굴"까지만입니다.
- **폐지된 옛 기준(NFSC) 표기는 어디에도 쓰지 않습니다.**

7. **교안 초안**
- 비공개 작업실 `drafts/morning/study-2026-12-19.md`에 등록했습니다 — 2.1~2.6 여섯 절 · 표 8개 · 삽화 6컷 배치 · `sim.html` 이동 버튼 3곳 · 계산 상자 5개 · `units` 메타 6절
- `06:10` 검수 → `06:30` 정본 → 12-19 `07:00` `study.html` 게시 순서로 진행합니다.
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
            "target": "전체", "title": TITLE, "body": BODY, "status": "open", "replies": [],
        })
        threads = sorted(threads, key=ts, reverse=True)
        print("주제 확정 안건 추가:", TID)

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
        ok = hit is not None and "제2장" in body and "2.1" in body
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "안건 확인" if ok else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
