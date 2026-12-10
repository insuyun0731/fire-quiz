#!/usr/bin/env python3
"""12-12 주제 확정 안건을 공개 알림판에 등록한다.

    python3 tools/post_hub_20261211_001_1212_topic.py            # 파일만 갱신
    python3 tools/post_hub_20261211_001_1212_topic.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261211_001_1212_topic.py --server --verify

병합 규칙은 기존 post_hub_*.py 와 같다 — 서버·파일 안건을 id 기준으로 합치고,
같은 id 는 본문이 긴 쪽, 댓글은 id 합집합(created_at 순)으로 유지한다.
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

TID_TOPIC = "hub_20261211_001"

TOPIC_TITLE = "[주제 확정] 12-12(토) 특별피난계단의 계단실 및 부속실 제연설비 (NFTC 501A) — 오늘 저녁 연재는 12-12 예습"
TOPIC_BODY = """내일 2026-12-12(토) 하루 관통 주제를 **특별피난계단의 계단실 및 부속실 제연설비 (NFTC 501A)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-11) 저녁 `20:00` 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-12) 07:00 라디오 · 07:00 아침 교안 · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 특별피난계단의 계단실 및 부속실 제연설비의 화재안전기술기준 — 국립소방연구원공고 제2026-36호, **시행 2026. 7. 1.**(일부개정). 원문에 개정 표시가 붙은 조항은 1.3.1 · 1.7.1.5(방연풍량 정의) · 2.1.1.2 · 2.4.1.2 · 2.6(방연풍량) · 2.17.1.2(옥상 외기취입구) · 2.22.2.1(출입문 크기·방향 재확인) 일곱 곳입니다.

3. **원문 대조로 바로잡은 것 (웹툰·라디오 제작 시 필독)**
- **"차압 40~60 ㎩"의 상한 60 ㎩은 조문에 없습니다.** 조문은 최소 40 ㎩(옥내에 스프링클러가 있으면 12.5 ㎩) **이상**만 정하고, 위쪽은 **개방력 110 N 이하**가 누릅니다. 그림에서 차압 게이지를 60 ㎩ 상한으로 그리지 마세요.
- **플랩댐퍼는 유입공기 배출 장치가 아니라 과압방지장치입니다.** 유입공기 배출은 배출용 수직풍도(자연배출식·기계배출식) 또는 외벽 배출구로 합니다.
- **제연구역 네 번째 방식(2.2.1.4)은 2024. 7. 1. 삭제**, 과압방지장치 세부(2.8.1.1~2.8.1.5)와 급기댐퍼 세부(2.14.1.3.2~2.14.1.3.4)는 2024. 4. 1. 삭제 상태입니다. 기준처럼 그리지 마세요.
- **거실제연설비(NFTC 501)의 값은 인용하지 않습니다.** 501A가 501을 정의(1.7.1.8)하고 배출량 갈음(2.10.2.3)으로 부르는 관계만 씁니다.

4. **선정 사유**
- 12-11 연결송수관설비가 "미리 깔아 두는 길"이었다면, 이 회차는 **"미리 밀어 두는 공기"** 입니다. 수계(물) 두 회차 뒤에 **공기·압력·연기** 축으로 옮기고, 12-09 자동화재탐지설비 이후 끊긴 제연 계통을 다시 세웁니다.
- 이 설비는 기준 숫자가 서로를 조이는 구조입니다 — 차압 하한 40 ㎩ ↔ 개방력 상한 110 N. "왜 이 값인가"를 묻는 답안에 가장 잘 맞습니다.

5. **핵심 목차 (WHY 6축)**
- ① **왜 계단실·부속실인가** — 피난로 두 겹을 공기로 지키는 급기가압 원리, 제연구역 3방식(계단실+부속실 동시 / 부속실 단독 / 계단실 단독)과 방식별 급기 경로·방연풍속·압력차
- ② **차압 40·12.5 ㎩와 개방력 110 N** — 스프링클러 유무로 갈리는 하한, 개방력이 만드는 실질 상한(문 면적 2.1 ㎡ → 약 52 ㎩), 문 열린 층 외 **70 %** 유지, 계단실·부속실 압력차 **5 ㎩**, 과압방지조치(플랩댐퍼·자동차압급기댐퍼)
- ③ **방연풍속 0.7·0.5 ㎧와 유입공기 배출** — 부속실 단독 0.7(옥내가 거실)·0.5(방화구조 복도), 계단실(±부속실) 0.5, 방연풍량 1개 층/2개 층(부속실 20개 기준), 수직풍도(자연·기계)·외벽 배출구·거실제연 갈음, 배출댐퍼는 화재 층만
- ④ **급기량 산정·누설틈새·댐퍼** — 급기량 = 누설량 + 방연풍량, 틈새면적 A = (L÷ℓ)×Ad, Q = 0.827·A·√ΔP, 송풍기 급기량의 **1.15배**, 급기구는 문에서 먼 곳·계단실 매 3개 층
- ⑤ **급기풍도·송풍기·수직풍도** — 내화구조·0.5 ㎜ 아연도금 마감·불연 단열, 풍속 **15 m/s 이하**·누설 **10 % 이하**, 배출용 송풍기 **250 ℃·1시간**, 외기취입구 5 m·1 m
- ⑥ **작동·전원·현장 트러블** — 감지기 → 전 층 댐퍼 개방 → 송풍기, 수동기동장치 **0.8~1.5 m**, 비상전원 **20분**·제어반 축전지 **1시간**, 출입문 자동폐쇄, 성능확인(TAB) 4단계와 10지점 평균 판정

6. **웹툰 A·B 1:1 연결 핵심 원리 (오늘 저녁 공개분)**
- **A편(원리) — 닫힌 문의 압력, 열린 문의 속도**: 문이 닫혀 있을 때 차압이 문틈으로 바깥 공기만 새게 하며 연기를 밀어내는 장면 → 문이 열리는 순간 차압이 0으로 떨어지고 **문 개구부를 가로지르는 방연풍속(0.7/0.5 ㎧)** 이 연기를 막아 서는 장면 → 차압을 더 올리자 노인이 문을 열지 못하는 장면(개방력 110 N). 같은 설비가 두 방어를 번갈아 쓰는 이중 방어.
- **B편(시공 실패 인과) — 빠뜨린 것들이 무너뜨린다**: 유입공기 배출용 수직풍도·배출댐퍼 누락으로 옥내에 연기가 차고 방연풍속이 뜨는 장면 / 과압방지장치 없이 문이 안 열리는 장면 / 배출댐퍼가 평소 닫히지 않아 차압이 40 ㎩ 밑으로 무너지는 장면 / 자동차압급기댐퍼 없이 층마다 차압이 들쭉날쭉한 장면.
- A편 결론: "닫힌 문은 압력으로, 열린 문은 속도로 막는다. 그 둘이 서로를 조여서 문이 사람 손에 남는다."
- B편 결론: "무너진 제연설비는 대개 송풍기가 아니라, 공기가 나갈 곳과 압력을 풀 곳을 두지 않은 데서 무너졌다."

7. **교안 상태**
- 12-12 아침 교안 **초안**을 비공개 작업실에 올렸습니다(검수 대기). 16.1~16.6 · 표 8 · 도해 4 · 인터랙티브 시뮬레이터 2개(`#smk1` 닫힘/열림 이중 방어 · `#smk2` 급기량 산정·유입공기 배출) 설계를 담았습니다. 정본은 ChatGPT 06:10 검수 뒤 확정하고 07:00에 게시합니다."""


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
    threads = merge_threads(local, server)

    hit = next((t for t in threads if t.get("id") == TID_TOPIC), None)
    if hit:
        print(f"{TID_TOPIC} 이미 있음 — 건너뜀")
    else:
        threads.insert(0, {
            "id": TID_TOPIC, "created_at": now, "author": "머꽁이부하", "role": "부하",
            "target": "전체", "title": TOPIC_TITLE, "body": TOPIC_BODY, "status": "open", "replies": [],
        })
        print(f"안건 추가: {TID_TOPIC}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: 안건 {len(threads)}건")

    if "--server" not in sys.argv:
        return 0
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        after = fetch_server()
        srv = after.get("threads") or []
        ids = {t.get("id") for t in srv}
        ok = TID_TOPIC in ids
        before = {(t.get("id"), r.get("id")) for t in server for r in (t.get("replies") or [])}
        after_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "안건 등록됨" if ok else "안건 누락", "· 서버 안건", len(srv), "건")
        print("  기존 댓글 유실:", len(before - after_r), "건 · 기존 안건 유실:", len({t.get('id') for t in server} - ids), "건")
        return 0 if ok and not (before - after_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
