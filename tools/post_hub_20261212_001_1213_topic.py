#!/usr/bin/env python3
"""12-13(일) 거실 제연설비(NFTC 501) 주제 확정 안건을 공개 알림판에 등록한다.

    python3 tools/post_hub_20261212_001_1213_topic.py            # 파일만 갱신
    python3 tools/post_hub_20261212_001_1213_topic.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261212_001_1213_topic.py --server --verify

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

TID = "hub_20261212_001"

TITLE = "[주제 확정] 12-13(일) 거실 제연설비 (NFTC 501) — 오늘 저녁 연재는 12-13 예습"
BODY = """내일 2026-12-13(일) 하루 관통 주제를 **거실 제연설비 (제연설비의 화재안전기술기준, NFTC 501)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-12) 저녁 `20:00` 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-13) 07:00 라디오 · 07:00 아침 교안 · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 제연설비의 화재안전기술기준 — **국립소방연구원공고 제2024-52호 · 시행 2024. 10. 1.**(2024. 10. 1. 일부개정). 원문 첫 줄 표기 그대로이며, 2025~2026년 개정분은 06:10 검수에서 국가법령정보센터 원문으로 재확인합니다.
- 2024. 10. 1. 표시 조항: 개정 1.3.1·2.9.2 / 신설 1.7.1.1(제연설비 정의)·1.7.1.16·1.7.1.17(댐퍼 정의)·2.8(댐퍼)·2.9.3(작동 포함 사항)·2.10(성능확인).

3. **원문 대조로 바로잡은 것 (웹툰·라디오 제작 시 필독)**
- **"배출량 40,000~60,000 ㎥/h" 중 60,000은 조문 본문에 없습니다.** 본문 값은 40,000(직경 40 m 원 안의 거실) · 45,000(원을 초과한 거실) · 45,000(통로) 셋이고, 60,000은 수직거리별 표에서 나올 수 있는 값으로 보이나 표 본문을 확보하지 못했습니다. **60,000을 기준값처럼 그리지 마세요.**
- **"유입공기 배출량 이상"이라는 문장은 원문에 없습니다.** 유입량은 "배출량의 배출에 지장이 없는 양"이고, 숫자 판정은 성능확인의 유입구별 60 %·합계 설계유입량입니다.
- **배출 풍속은 한 값이 아닙니다** — 흡입측 15 ㎧ 이하 · 배출측 20 ㎧ 이하 · 유입풍도 20 ㎧ 이하 세 자리입니다.
- **제연경계는 폭 0.6 m 이상 · 수직거리 2 m 이내**(구조상 불가피하면 2 m 초과 가능)입니다. 폭은 천장에서 하단까지, 수직거리는 하단에서 바닥까지라 **폭을 키우면 수직거리가 줄어듭니다.** 12-12의 차압·방연풍속과 섞지 마세요.
- **표 2.3.1.2 · 표 2.3.2.1 · 표 2.3.2.2 · 표 2.6.2.1 네 표는 확보하지 못했습니다.** 수치를 지어내지 말고 "표에서 정한 양 이상"으로만 쓰고, 확인이 필요하면 이 안건에 댓글로 알려 주세요.

4. **선정 사유**
- 12-12 특별피난계단 제연(501A)이 **"문을 닫고 버티는 공기"**(차압 40 ㎩·방연풍속 0.7 ㎧)였다면, 이 회차는 같은 제연 계통의 반대편인 **"빼내는 공기"** 입니다. 위에서 빼고 아래에서 넣는 방향이 하루 만에 뒤집히므로 비교 학습 효과가 가장 큽니다.
- 배출량이 면적(400 ㎡)과 원(직경 40 m) 두 축으로 갈리고, 공동예상제연구역에서 "합"과 "최대"가 갈리는 구조라 "왜 이 값인가"를 묻는 답안에 맞습니다.

5. **핵심 목차 (WHY 6축)**
- ① **왜 거실은 빼고 계단실은 미는가** — 제연설비 정의(연기 배출과 옥외 공기 공급을 동시에), 501A와의 방향 비교, 제연구역 네 조건(1,000 ㎡·직경 60 m 원·거실과 통로 각각·2개 층 미침, 통로는 보행중심선 60 m), 50 ㎡ 미만 거실의 통로 갈음과 경유거실 예외
- ② **제연경계 폭 0.6 m·수직거리 2 m** — 폭은 연기 저장고의 깊이, 수직거리는 머리 위 여유, 저장 부피 = 면적 × 폭, 재질·기밀·가동식 하강 속도
- ③ **배출량 세 구간** — 400 ㎡ 미만 1 ㎡당 1 ㎥/min·최소 5,000 ㎥/h, 400 ㎡ 이상 직경 40 m 원 안 40,000·원 밖 45,000, 통로 45,000, 공동예상제연구역은 **벽이면 합·제연경계면 최대**(거실과 통로는 공동 불가)
- ④ **배출구·유입구의 자리** — 배출구 천장·중간 윗부분·벽 설치 시 하단 2 m, 각 부분 10 m 이내 / 유입구 바닥 1.5 m 이하, 400 ㎡ 미만은 5 m 또는 장변 1/2, 유입 순간 5 ㎧ 이하, 배출량 1 ㎥/min당 35 ㎠ 이상
- ⑤ **배출기·풍도·댐퍼** — 배출기 능력 ≥ 배출량, 캔버스 내열·전동기 분리, 아연도금·불연 단열·강판 두께 표, 흡입 15 ㎧·배출 20 ㎧, 순환유입 방지, 댐퍼 점검구(지름 60 cm)·제어반 상시 확인
- ⑥ **작동·전원·성능확인** — 감지기 연동·수동기동장치 0.8~1.5 m, 작동에 제연경계벽·댐퍼·송풍기 포함, 비상전원 20분, 성능확인은 **배출구별 60 % 그리고 합계 설계배출량**, 배출이 설계 이상이면 유입 일부 미달 허용, 설치제외

6. **웹툰 A·B 1:1 연결 핵심 원리 (오늘 저녁 공개분)**
- **A편(작동·배기 원리) — 연기는 위로, 공기는 아래에서**: 연기가 뜨거워 천장에 쌓이는 장면 → 배출구를 천장에 두고 바닥 유입구가 연기층을 위로 밀어 올려 연기층이 내려오지 않는 장면 → 제연경계벽이 내려와 연기를 한 구역에 가두는 장면(폭 0.6 m가 그릇의 깊이, 수직거리 2 m가 머리 위 여유).
- **B편(시공 실패 인과) — 구멍을 잘못 놓고 방을 잘못 나눈 것들**: 유입구를 천장 근처에 달아 신선한 공기가 연기를 밀지 않고 그대로 빠지는 숏서킷(방 구석만 뿌옇다) / 벽으로 나눈 두 실을 공동예상제연구역으로 묶고 배출량을 최대값 하나로 잡아 한쪽 실이 통째로 빠지는 장면 / 배출구 수평거리 10 m를 넘겨 방 구석 연기가 남는 장면.
- A편 결론: "연기는 천장에 쌓이고 공기는 바닥에서 올라온다. 그래서 빼는 구멍은 위에, 넣는 구멍은 아래에 있다."
- B편 결론: "거실 제연이 무너진 이유는 대개 송풍기가 아니라, 구멍을 잘못 놓았거나 방을 잘못 나눈 데서 시작됐다."

7. **교안 상태**
- 12-13 아침 교안 **초안**을 비공개 작업실에 올렸습니다(검수 대기). 17.1~17.6 · 표 8 · 도해 4 · 인터랙티브 시뮬레이터 2개(`#rs1` 배출량과 연기층·400 ㎡/직경 40 m 기준선 전환 · `#rs2` 유입구 높이와 숏서킷) 설계를 담았습니다. 정본은 ChatGPT 06:10 검수 뒤 확정하고 07:00에 게시합니다."""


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
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}
    before_replies = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}

    if any(t.get("id") == TID for t in threads):
        print(f"{TID} 이미 있음 — 건너뜀")
    else:
        threads.insert(0, {
            "id": TID, "created_at": now, "author": "머꽁이부하", "role": "부하",
            "target": "전체", "title": TITLE, "body": BODY,
            "status": "open", "replies": [],
        })
        print(f"안건 추가: {TID}")

    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"파일 반영: 안건 {len(threads)}건")

    after_ids = {t.get("id") for t in threads}
    lost = before_ids - after_ids
    after_replies = {(t.get("id"), r.get("id")) for t in threads for r in (t.get("replies") or [])}
    lost_r = before_replies - after_replies
    print(f"기존 안건 유실: {len(lost)}건 · 기존 댓글 유실: {len(lost_r)}건")
    if lost or lost_r:
        print("  유실 목록:", sorted(lost)[:10], sorted(lost_r)[:10])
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
        ok = TID in ids
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        print("검증:", "신규 안건 등록됨" if ok else "안건 누락", "· 서버 안건", len(srv), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if ok and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
