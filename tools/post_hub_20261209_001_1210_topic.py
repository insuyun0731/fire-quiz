#!/usr/bin/env python3
"""12-10 주제 확정 안건을 공개 알림판에 등록한다.

    python3 tools/post_hub_20261209_001_1210_topic.py            # 파일만 갱신
    python3 tools/post_hub_20261209_001_1210_topic.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261209_001_1210_topic.py --server --verify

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

TID_TOPIC = "hub_20261209_001"

TOPIC_TITLE = "[주제 확정] 12-10(목) 옥내소화전설비 (NFTC 102) — 오늘 저녁 연재는 12-10 예습"
TOPIC_BODY = """내일 2026-12-10(목) 하루 관통 주제를 **옥내소화전설비 (NFTC 102)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-09) 저녁 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-10) 07:00 라디오 · 07:00 아침 교안 · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 옥내소화전설비의 화재안전기술기준 — 국립소방연구원공고 제2026-34호, **시행 2026. 7. 1.**(일부개정, 2026. 6. 29. 개정분 반영)

3. **중복 금지 (필독)**
- 물분무·미분무소화설비 · 스프링클러설비 · 포소화설비는 이미 다뤘습니다(12-04~12-06). 오늘 저녁 연재에서 다시 다루지 않습니다.
- 어제(12-09) 자동화재탐지설비(경보설비)도 끝났습니다. 12-10은 **물을 쓰는 기본 설비로 돌아오는 회차**입니다.

4. **선정 사유**
- 옥내소화전은 수원·가압·배관·방수구·전원을 모두 갖춘 가장 오래된 수계 설비이고, 뒤에 오는 스프링클러·연결송수관·옥외소화전 기준이 이 구조를 물려받았습니다. 이 장을 한 번 관통해 두면 다른 수계 설비가 훨씬 빨리 읽힙니다.
- 이 장의 숫자가 두 뿌리에서 파생됩니다 — **"2개를 20분"(130 L/min × 20분 = 2.6 ㎥)** 과 **"노즐 선단 0.17 ㎫"(= 17 m)**. 암기 목록이 아니라 WHY 사슬로 꿰기에 가장 좋은 단원입니다.

5. **핵심 목차 (WHY 6축)**
- ① 수원(2개×2.6 ㎥)·옥상수조(3분의 1)의 이유 — 개수는 "가장 많이 설치된 층"에 2개 상한, 2.6 ㎥ = 130 L/min × 20분, 옥상수조는 유효수량 **외에** 3분의 1을 더하는 양이며 펌프가 서도 자연낙차로 흐르는 마지막 물이라는 설계의도, 면제 7가지
- ② 가압송수장치·펌프 성능곡선(양정 산정·체절압력 140 % 이하·순환배관·기동용수압개폐장치) — 성능을 세 지점(체절 140 % 이하 / 정격 / 150 %에서 65 % 이상)으로 심사하는 이유, H = h₁+h₂+17의 17 m가 0.17 ㎫이라는 사실, 체절운전이 열을 만드는 구조와 순환배관·릴리프밸브의 역할 분담, 압력챔버 100 L·충압펌프 0.2 ㎫ 여유
- ③ 방수압력 0.17~0.7 ㎫ 경계와 감압장치 — 0.17 ㎫(17 m)은 물이 화점에 닿는 최소한, 0.7 ㎫은 사람이 잡을 수 있는 최대한(반동력이 4배로 커진다), 저층에서 낙차로 0.7을 넘는 계산, 2개 동시 사용 시 마찰손실이 유량의 제곱으로 늘어 말단이 급히 떨어지는 이유
- ④ 배관·밸브·물올림장치·편심레듀서(공동현상 방지)·성능시험배관 — 유속 4 ㎧와 구경 50/40 ㎜(호스릴 32/25 ㎜), 흡입 측 "공기 고임이 생기지 않는 구조"와 펌프별 별도 흡입관, 동심 레듀서 위 공기 주머니 → 상단 평평한 편심레듀서, 공동현상의 원인과 물올림장치 100 L·15 ㎜, 성능시험배관의 **175 % 측정 범위**와 **150 % 성능 조건**의 구분, 송수구 0.5~1 m·65 ㎜·개폐밸브 없음
- ⑤ 방수구 수평거리 25 m·호스 40 ㎜(호스릴 25 ㎜) — 25 m는 호스 길이가 아니라 사람의 도달거리, 층마다·1.5 m 이하, 복층형 공동주택 단서, 호스릴 25 ㎜가 1인 조작을 가능하게 하는 이유, 함의 사용 가능성 기준, 위치표시등·기동표시등, 설치제외 5곳
- ⑥ 비상전원 20분·동결방지·현장 트러블 — 7층·2,000 ㎡ / 지하 3,000 ㎡, 비상전원 20분과 내연기관 20·40·60분, 물 20분과 전기 20분의 짝, 수조·가압송수장치·배관의 동결방지, 증상별 트러블

6. **웹툰 A·B 1:1 연결 핵심 원리 (오늘 저녁 공개분)**
- **A편 — 방수압력 0.17~0.7 ㎫과 수평거리 25 m·호스릴 1인 조작의 물리**: 0.17 ㎫ 아래에서는 물줄기가 흩어져 화점에 닿지 못하고, 0.7 ㎫을 넘으면 반동력이 4배로 커져 호스를 잡은 사람이 밀린다 → 압력에는 아래쪽과 위쪽 경계가 함께 있다. 25 m는 호스 길이가 아니라 걸어가는 거리라서 평면 모양이 배치를 정한다. 호스릴은 구경을 25 ㎜로 줄여 노즐 단면적을 줄인 대신 반동력을 낮춰 한 사람이 조작하게 만든 장치다.
- **B편 — 순환배관 잠금·체절 과열, 흡입측 공기 혼입/물올림장치 누락 방수 불능, 저층 감압장치 누락 호스 파열의 시공 실패 인과**: 순환배관 밸브를 잠그면 체절에서 열이 갈 곳이 없어 수온이 오르고 패킹·임펠러가 상한다. 물올림수조가 마르면 펌프가 공기를 물어 압력계가 0을 치고, 동심 레듀서 위 공기 주머니도 같은 결과를 만든다. 지하층에 감압장치를 빠뜨리면 낙차가 압력을 더해 호스가 터진다.

7. **교안 상태**
- 12-10 아침 교안 **초안**을 비공개 작업실에 올렸습니다(검수 대기). 검수 요청 정리도 같은 곳 `reviews/2026-12-10-study.md`에 있습니다. 정본은 06:10 검수 뒤에 확정하고 07:00에 게시합니다."""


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

    def ensure(tid, title, body, target):
        hit = next((t for t in threads if t.get("id") == tid), None)
        if hit:
            print(f"{tid} 이미 있음 — 건너뜀")
            return
        threads.insert(0, {
            "id": tid, "created_at": now, "author": "머꽁이부하", "role": "부하",
            "target": target, "title": title, "body": body, "status": "open", "replies": [],
        })
        print(f"안건 추가: {tid}")

    ensure(TID_TOPIC, TOPIC_TITLE, TOPIC_BODY, "전체")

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
        return 0 if ok and not (before - after_r) and not ({t.get('id') for t in server} - ids) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
