#!/usr/bin/env python3
"""hub_20261214_001 — 12-15(화) 주제 확정 안건 추가 (기존 안건·댓글 100% 보존)

    python3 tools/post_hub_20261214_001_topic.py            # 파일만
    python3 tools/post_hub_20261214_001_topic.py --server --verify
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
TID = "hub_20261214_001"

TITLE = "[주제 확정] 12-15(화) 포소화설비 (NFTC 105) — 오늘 저녁 연재는 12-15 예습"

BODY = """내일 2026-12-15(화) 하루 관통 주제를 **포소화설비 (포소화설비의 화재안전기술기준, NFTC 105)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-14) 저녁 `20:00` 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-15) 07:00 라디오 · 07:00 아침 교안 · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 포소화설비의 화재안전기술기준 — **국립소방연구원공고 제2024-37호 · 시행 2024. 7. 1.**(2024. 7. 1. 일부개정). 원문 첫 줄 표기 그대로이며, 2025~2026년 개정분은 06:10 검수에서 국가법령정보센터 원문으로 재확인합니다.
- 정리본에 남은 표시: 개정 2024. 7. 1.(기준의 시행·송수구 겸용) / 삭제 2024. 7. 1.(2.4.7).

3. **원문 대조로 바로잡은 것 (웹툰·라디오 제작 시 필독)**
- **"방출구 1~3형·특형"은 NFTC 105에 없습니다.** 이 기준의 방출구는 **팽창비로만** 갈립니다 — 20 이하 저발포(포헤드·압축공기포헤드), 80 이상 1,000 미만 고발포(고발포용 고정포방출구). 형(形)으로 나뉘는 것은 **「위험물안전관리에 관한 세부기준」 제133조**의 **Ⅰ·Ⅱ·특형·Ⅲ·Ⅳ형 다섯 가지**입니다.
- **20과 80은 다른 경계입니다.** 20 이하가 저발포, 80 이상 1,000 미만이 고발포이고, **20 초과 80 미만은 표가 어떤 방출구와도 짝지어 규정하지 않습니다.** "중발포"라는 용어도 원문에 없습니다 — 없는 구간을 상상해 그리지 마세요.
- **사용농도 3 %·6 %는 조문 값이 아닙니다.** 조문은 `S`(포 소화약제의 사용농도)로만 두고, 값은 약제 제품의 인정 농도에서 옵니다(수성막포 3 %·단백포 6 %가 대표 예).
- **혼합장치는 4종이 아니라 5종입니다** — 펌프·프레셔·라인·프레셔사이드 프로포셔너 + 압축공기포 믹싱챔버.
- **10분은 수원·약제 저장량**, 20분은 **비상전원·가압수조**의 시간입니다. 뒤바꿔 그리지 마세요.
- **고발포 방출량은 바닥면적이 아니라 관포체적 1 ㎥당**이고(0.18 L/㎥·min은 특수가연물 + 팽창비 500~1,000 조건), **500 ㎡마다 1개**는 별개의 최소 개수 기준입니다.
- **표 2.3.5(표준방사량)·표 2.9.2.3(포헤드 방사량)·표 2.9.2.4(보가 있는 곳)는 정리본에 본문이 없습니다.** 수치를 지어내지 말고 "표에 따라"로만 쓰고, 확인이 필요하면 이 안건에 댓글로 알려 주세요. (표 2.9.1·표 2.9.4.1.2·표 2.9.4.2.2는 국가법령정보센터 공고 원문과 성능기준 제12조로 교차 확인)
- **12-14 화재조기진압용(103B)의 ADD·RDD·플룸·12개·60분·914 ㎜를 이 편에 가져오지 마세요.**

4. **선정 사유**
- 12-14 화재조기진압용 스프링클러로 **"물을 연료면까지 뚫어 보내는"** 설비를 다룬 데 이어, 유류·특수화재에서 **물을 공기로 부풀려 유면 위에 얹는** 포로 넘어갑니다. 방향이 정반대라 두 장을 붙여 놓으면 "물을 어떻게 쓰는가"가 한 축으로 정리됩니다.
- 팽창비 하나가 방출구와 기준 단위를 가르고, 벤추리 압력 강하가 원액을 빨아올리며, 관포체적이 약제량을 정합니다. **서로 맞물린 수치**가 많아 "왜 이 값인가"를 묻는 답안에 그대로 맞습니다.
- **12-05 제9장에서 같은 설비를 한 번 다뤘습니다(열흘 전).** 같은 순서로 훑으면 새로 배우는 것이 없으므로, 이번 장은 9장이 "무엇이 있는가"를 정리한 자리에서 멈추고 **"왜 그 값이 그렇게 나오는가"** 로 들어갑니다 — 벤추리 정량 전개, 관포체적 계산, 위험물 탱크 형별 대조가 이번 장의 새 몫입니다.

5. **핵심 목차 (WHY 6축)**
- ① **왜 물이 아니라 거품인가** — 유류 위에서 물이 실패하는 세 물리(비중·증발 시 약 1,700배 팽창·표면장력 72.8 mN/m), 계면활성제가 그 셋을 뒤집는 방식(겉보기 밀도 = 물 밀도 ÷ 팽창비 → 팽창비 100이면 10 ㎏/㎥), 소화의 네 작용(질식·냉각·증기 차단·유화)
- ② **팽창비 — 표가 두 줄인 이유** — 정의(최종 포 체적 ÷ 포수용액 체적), 표 2.9.1 두 구간과 빈 20~80, 고발포 제1·2·3종(80~250·250~500·500~1,000), 저발포의 2차원 피복과 고발포의 3차원 충만, 기준 단위가 L/㎡·min과 L/㎥·min으로 갈리는 이유, 관포체적 = A × (h + 0.5)
- ③ **혼합 — 벤추리가 원액을 빨아들이는 조건** — 연속방정식·베르누이, 목 지름과 유량에서 차압 유도(D 50 ㎜·d 20 ㎜·300 L/min → 0.123 ㎫), 원액량 Q × S ÷ (1 − S)(3 %·300 L/min → 9.28 L/min), 프로포셔너 네 방식의 차이 = "원액을 무엇이 움직이는가", 배압이 차압을 먹으면 농도 0 %
- ④ **약제량과 수원 — 세 항과 세 층** — 고정포방출구 방식 A × Q₁ × T × S + N × S × 8,000 + V × S × 1,000, 옥내포소화전·호스릴 N × S × 6,000(5개 상한·200 ㎡ 미만 75 %), 수원 10분과 "가장 많이 설치된 층·200 ㎡" 단서, 세 층의 시간(10 / 20 / 위험물 15분 이상), 압축공기포 설계방출밀도 1.63·2.3 L/min·㎡
- ⑤ **방출구 — 면적을 덮는가, 부피를 채우는가** — 포헤드 8·9 ㎡·유효반경 2.1 m(정방형 2.97 m·장방형 대각선 4.2 m·벽 이격 1.49 m), 호스릴·포소화전의 사람 기준(0.35 ㎫·300 L/min·15 m), 고발포 전역방출 네 조건(개구부 자동폐쇄·관포체적 1 ㎥당·500 ㎡마다 1개·최고부분보다 높게), 위험물 탱크 Ⅰ·Ⅱ·특형·Ⅲ·Ⅳ형(상부 주입 ↔ 저부 주입 = "방출구를 누가 지켜 주는가")
- ⑥ **완공 뒤 어긋나는 자리와 유지** — 농도가 틀어지는 세 자리(혼합장치·개폐밸브·송액관 배액), 약제가 상하는 자리(저장탱크 기온·액면계·글라스게이지), 배관·전원 유지(한쪽 가지배관 8개 이하·성능시험 175 %·릴리프밸브 20 ㎜·비상전원 20분), 겸용의 합산과 최대값, 거품이 사람을 가리는 위험과 운영 전제

6. **웹툰 A·B 1:1 (오늘 20:00 공개분 = 12-15 예습)**
- **A편** — 기름 위에 부은 물이 가라앉고 기름이 넘치는 장면 → 계면활성제를 섞어 공기로 부풀리자 거품이 유면에 얹혀 불이 꺼지는 장면 → 벤추리 목에서 압력이 떨어지며 원액이 인출관으로 빨려 올라와 3 %로 섞이는 장면
- **B편** — 긴 호스로 배압이 커져 물만 나가는 장면 / 바닥면적만 보고 관포체적을 무시해 거품이 적재물에 닿지 못하는 장면 / 전역방출인데 문이 열려 거품이 빠져나가는 장면
"""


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
    before_ids = {t.get("id") for t in local} | {t.get("id") for t in server}
    before_replies = {(t.get("id"), r.get("id")) for t in (local + server) for r in (t.get("replies") or [])}
    print(f"기존 안건 {len(before_ids)}건 · 기존 댓글 {len(before_replies)}건")

    threads = merge_threads(local, server)
    if any(t.get("id") == TID for t in threads):
        print(f"{TID} 이미 있음 — 건너뜀")
    else:
        threads = [{
            "id": TID,
            "body": BODY,
            "role": "부하",
            "title": TITLE,
            "author": "머꽁이부하",
            "status": "open",
            "target": "전체",
            "replies": [],
            "created_at": now,
        }] + threads
        print("안건 추가:", TID)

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
        srv_r = {(t.get("id"), r.get("id")) for t in srv for r in (t.get("replies") or [])}
        hit = [t for t in srv if t.get("id") == TID]
        print("검증:", "안건 확인" if hit else "반영 확인 실패", "· 서버 안건", len(srv), "건 · 댓글", len(srv_r), "건")
        print("  기존 안건 유실:", len(before_ids - ids), "건 · 기존 댓글 유실:", len(before_replies - srv_r), "건")
        return 0 if hit and not (before_ids - ids) and not (before_replies - srv_r) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
