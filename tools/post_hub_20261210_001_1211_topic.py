#!/usr/bin/env python3
"""12-11 주제 확정 안건을 공개 알림판에 등록한다.

    python3 tools/post_hub_20261210_001_1211_topic.py            # 파일만 갱신
    python3 tools/post_hub_20261210_001_1211_topic.py --server   # Supabase 까지 반영
    python3 tools/post_hub_20261210_001_1211_topic.py --server --verify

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

TID_TOPIC = "hub_20261210_001"

TOPIC_TITLE = "[주제 확정] 12-11(금) 연결송수관설비 (NFTC 502) — 오늘 저녁 연재는 12-11 예습"
TOPIC_BODY = """내일 2026-12-11(금) 하루 관통 주제를 **연결송수관설비 (NFTC 502)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-10) 저녁 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-11) 07:00 라디오 · 07:00 아침 교안 · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 연결송수관설비의 화재안전기술기준 — 국립소방연구원공고 제2026-37호, **시행 2026. 7. 1.**(일부개정). 원문에 개정 표시가 붙은 조항은 2.3.1.2.1·2.3.1.2.2(계단 부속실 옥내 출입구 기준, 2026. 6. 29.)입니다.

3. **중복 금지 (필독)**
- 12-10 옥내소화전설비(102)와 12-09 자동화재탐지설비(203)를 반복하지 않습니다. 12-11은 **같은 수계 설비를 소방대 기준으로 다시 꿰는 회차**입니다 — 옥내소화전과의 비교는 하되 같은 내용을 다시 쓰지 않습니다.
- **502에는 릴리프밸브 조항이 없습니다**(102에만 있습니다). 웹툰·라디오에서 102의 릴리프밸브를 가져오지 마세요.
- **502에는 유속(4 ㎧) 규정도 없습니다.** 102의 유속 기준을 그대로 옮기지 마세요.

4. **선정 사유**
- 옥내소화전은 건물 안 사람이 수원·펌프로 직접 뿌리는 설비이고, 연결송수관은 **수원도 펌프도 없이** 소방대가 송수구에서 밀어 올려 고층 방수구로 방수하는 설비입니다. 설비 안에 물을 만드는 장치가 없다는 한 가지 사실이 모든 기준을 "**미리 두는 것**"으로 바꿉니다.
- 같은 물리(낙차·마찰손실·노즐 압력)를 **다른 사용자** 기준으로 다시 계산하는 회차라 비교 학습 효과가 가장 큽니다. 0.17 → 0.35 ㎫, 25 → 50 m, 130 → 2,400 L/min이 왜 커졌는지가 그 자체로 답이 됩니다.

5. **핵심 목차 (WHY 6축)**
- ① **계통과 소방대의 동선** — 송수구 → 연결배관 → 주배관 → 방수구 → 방수기구함 → 화점. 수원·펌프가 없는 설비라는 사실, 옥내소화전과의 6항 비교(물·압력의 주체, 압력, 거리, 구경, 동시 사용)
- ② **습식·건식 31 m·지상 11층** — 높으면 배관에 물을 채워 두는 이유(송수 즉시 방수 vs 공기를 밀어내는 시간), 습식의 대가(동결·누수), 건식 자동배수밸브가 체크밸브 앞뒤 **2개**인 이유
- ③ **송수구 65 ㎜ 쌍구형·0.5~1 m·수직배관마다 1개** — 102와 정반대인 개폐밸브 **조건부 허용**과 탬퍼스위치(감시제어반 표시·경보음·동작시험·도통시험·내화전선), 송수압력범위 표지가 필요한 이유
- ④ **주배관 100 ㎜·방수구 50 m/25 m** — 502에 유속 규정이 없어 구경 하한으로 정한 구조(100 ㎜에서 5.09 ㎧), 옥내소화전 100 ㎜ 배관과 겸용, 방수구는 층마다·계단 5 m·각 부분 50 m(지하가·지하 3,000 ㎡ 이상 25 m), 설치제외 3종, 11층 이상 쌍구형
- ⑤ **방수기구함 3개 층마다·15 m 호스** — 피난층 기준 3개층마다(1·4·7·10·13층 예), 그 층 방수구에서 5 m 이내, 쌍구형은 단구형의 2배·관창 2개, 축광식 표지. **방수구는 층마다, 기구는 3개 층마다 — 주기가 다릅니다.**
- ⑥ **70 m 가압송수장치·0.35 ㎫·2,400 L/min** — 70 m에서 소방차 압력이 낙차(0.686 ㎫)에 다 먹히는 계산, 토출량 2,400(계단식 1,200)+800 가산(5개 상한), 0.35 ㎫=35.7 m, 수조 150 %×5분=18 ㎥, 유량측정장치 175 %, 순환배관·물올림장치 100 L·압력챔버 100 L·충압 0.2 ㎫, 송수구 옆 수동스위치, 비상전원 20분

6. **웹툰 A·B 1:1 연결 핵심 원리 (오늘 저녁 공개분)**
- **A편(원리) — 소방차 송수에서 고층 방수까지**: 건식 배관에 물이 밀려 올라가며 공기를 밀어내는 장면(물기둥이 끊긴다) vs 습식 배관에 이미 물이 차 있어 호스를 무는 순간 방수되는 장면 → **왜 31 m·11층부터는 물을 채워 두는가**. 70 m 건물에서 소방차 압력이 낙차에 다 먹혀 노즐에서 물이 뚝뚝 떨어지는 장면 → **왜 70 m부터는 설비가 펌프를 더하는가**. 가압송수장치가 켜지며 물줄기가 살아나는 마지막 컷.
- **B편(시공 실패 인과) — 미리 두지 않은 것들**: 송수구 연결배관 개폐밸브가 잠겨 물이 안 올라가는데 탬퍼스위치가 없어 아무도 모르는 장면 / 건식인데 배관 쪽 자동배수밸브를 빼 겨울에 관이 갈라진 장면 / 방수기구함을 3개 층 간격으로 두지 않아 소방대가 호스를 못 찾는 장면 / 순환배관·성능시험배관·물올림장치가 빠져 펌프가 서는 장면.
- A편 결론: "높은 건물에서는 물리기 전에 이미 물이 차 있어야 하고, 70 m 위에서는 소방차의 힘만으로 노즐까지 닿지 않는다."
- B편 결론: "연결송수관이 무너진 이유는 대개 펌프가 아니라, 소방대가 손을 뻗기 전에 미리 두지 않은 것들에 있었다."

7. **교안 상태**
- 12-11 아침 교안 **초안**을 비공개 작업실에 올렸습니다(검수 대기). 15.1~15.7 · 표 10 · 도해 4 · 인터랙티브 시뮬레이터 3개 설계를 담았습니다. 정본은 ChatGPT 06:10 검수 뒤에 확정하고 07:00에 게시합니다."""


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
