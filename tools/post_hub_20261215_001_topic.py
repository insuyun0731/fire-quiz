#!/usr/bin/env python3
"""hub_20261215_001 — 12-16(수) 주제 확정 안건 추가 (기존 안건·댓글 100% 보존)

    python3 tools/post_hub_20261215_001_topic.py            # 파일만
    python3 tools/post_hub_20261215_001_topic.py --server --verify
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
TID = "hub_20261215_001"

TITLE = "[주제 확정] 12-16(수) 분말소화설비 (NFTC 108) — 오늘 저녁 연재는 12-16 예습"

BODY = """내일 2026-12-16(수) 하루 관통 주제를 **분말소화설비 (분말소화설비의 화재안전기술기준, NFTC 108)** 로 확정했습니다.

1. **적용 대상**
- 오늘(12-15) 저녁 `20:00` 정식 예습 웹툰 A·B (`kind: "serial"` 표기)
- 내일(12-16) 07:00 라디오 · 07:00 아침 교안(제20장) · 13:00 화안기/기술사 30문제 · 18:00 저녁 서술형

2. **판본**
- 분말소화설비의 화재안전기술기준 — **국립소방연구원공고 제2023-3호 · 발령·시행 2023. 2. 10.**(일부개정). **2026-12-15 조회 기준 2024~2026년 개정분이 없고 이 판본이 현행**입니다(국가법령정보센터 현행 행정규칙 목록).
- 같은 목록에서 **성능기준 NFPC 108은 소방청고시 제2026-15호(2026. 5. 4. 일부개정)** 입니다 — 기술기준과 성능기준의 판본이 갈립니다. 교안·문제는 기술기준으로 서술하고, 성능기준 충족 여부는 1.2.2 관계로만 언급합니다.

3. **원문 대조로 바로잡은 것 (웹툰·라디오 제작 시 필독)**
- **토너먼트 배관 금지·곡률반경·이송유속은 NFTC 108에 없습니다.** 2.6(배관)이 정하는 것은 전용·재료(강관 KS D 3507, 축압식 2.5~4.2 ㎫는 KS D 3562 스케줄 40 이상)·동관·밸브 개폐 표시·부속·확관형 분기배관 인증 여섯 가지뿐입니다. 토너먼트 금지는 스프링클러(103)·포헤드(105) 가지배관 규정입니다.
- **정압작동장치는 용기 하나의 주밸브를 여는 장치입니다**(2.1.2.3). 여러 용기의 일제 개방은 기동장치(2.4.2)·전자개방밸브(2.2.2·2.4.2.2)·집합관(1.7.1.5)이 맡습니다. "일정 압력에서 일제 방출"로 그리지 마세요.
- **호스릴 약제량은 50·30·20 ㎏**(표 2.3.2.3, 노즐 하나당)이고 **1분당 방출량은 45·27·18 ㎏**(표 2.8.4.4)입니다. 150·90·45 ㎏은 이 기준에 없습니다. 45 ㎏은 제1종의 **분당 방출량**입니다.
- **호스릴에는 방출시간 규정이 없습니다.** 30초는 전역·국소방출의 저장량 방출 조건입니다(2.8.1.2·2.8.2.2).
- **A·B·C급 구분은 이 기준에 없습니다.** 2.3.1은 네 종 한정과 "차고·주차장은 제3종" 단서만 둡니다. 제3종의 주성분 정의는 "인산염"이고(1.7.1.14), 제1인산암모늄은 대표 제품입니다.
- **개구부는 "보정"이 아니라 "가산"입니다**(2.3.2.1.2). 가산량 ÷ 체적 단가는 세 종 모두 **7.5 ㎥**입니다.
- **충전비는 자리마다 다릅니다** — 저장용기는 **0.8 이상**(2.1.2.4), 기동용가스용기는 **1.5 이상 1.9 이하**(2.4.2.3.3).
- **표 2.1.2.1·2.3.2.1.1·2.3.2.1.2·2.3.2.3·2.8.4.4와 식 (2.3.2.2)의 X·Y는 국가법령정보센터 공고 원문 PDF(flSeq 146172497)로 확인했습니다** — X 5.2·3.2·2.0 / Y 3.9·2.4·1.5(제1종·제2·3종·제4종). 12-08 제12장이 미확인으로 남긴 항목이 이번에 닫혔습니다.
- **12-15 포소화설비의 팽창비·관포체적·벤추리 수치, 12-14 화재조기진압용의 ADD·RDD·플룸·60분을 이 편에 가져오지 마세요.**

4. **선정 사유**
- 12-15 포소화설비로 **액체를 공기로 부풀려 부피를 늘리는** 설비를 다룬 데 이어, **고체를 잘게 갈아 표면을 늘리는** 분말로 넘어갑니다. 질문은 같고 해법이 반대라 두 편을 붙여 놓으면 "같은 질량으로 더 넓은 면을 어떻게 만드는가"가 한 축으로 정리됩니다.
- 20 ㎛ 입자 1 ㎏의 표면적이 약 136 ㎡(모래 1 ㎜의 약 60배), 열분해 기체 267·224·390 L/㎏, 세 식(체적·국소식·노즐당), 질소 40 vs 10 L/㎏처럼 **서로 맞물린 수치**가 많아 "왜 이 값인가"를 묻는 답안에 그대로 맞습니다.
- **12-08 제12장에서 같은 설비를 여덟 절로 다뤘습니다(여드레 전).** 이번 장은 12장이 "무엇이 있는가"를 정리한 자리에서 멈추고 **"왜 그 값이 그렇게 나오는가"** 로 들어갑니다 — 표면적·열분해 정량, 세 식의 끝까지 전개, **국소방출식 X·Y 확정**, 내용적과 충전비의 연결이 이번 장의 새 몫입니다.

5. **핵심 목차 (WHY 6축)**
- ① **왜 가루인가** — 입자 표면적(20 ㎛·1 ㎏ = 약 136 ㎡), 열분해 기체(제1종 267 L·제2종 224 L·제3종 390 L/㎏), 라디칼 부촉매, 제3종만 남기는 메타인산 유리질 피막, 네 종의 필요량 0.60·0.36·0.36·0.24 ㎏/㎥
- ② **세 가지 방출 방식** — 전역(체적·밀폐·개구부 가산) / 국소(방호공간·벽면적비) / 호스릴(사람·노즐당 50·30·20 ㎏), 기준 단위가 ㎥·방호공간·노즐로 갈리는 이유, 왜 30초인가(종단속도 2.7 ㎝/s → 1분 1.6 m)
- ③ **세 식의 전개** — `V × q + A개 × q개`(200 ㎥·제3종·개구부 2 ㎡ → 77.4 ㎏·2.58 ㎏/s), `Q = X − Y(a ÷ A)`(제1종·50 ㎥·a/A 0.25 → 232.4 ㎏), 호스릴 1.11분(67초), 내용적 0.8~1.25 L/㎏과 충전비 0.8
- ④ **가압가스와 정압작동** — 질소 40 L/㎏(가압식) vs 10 L/㎏(축압식), 이산화탄소 20 g/㎏ + 청소분, 단위가 갈리는 이유, 정압작동장치의 기능, 안전밸브 1.8배·0.8배, 압력조정기 2.5 ㎫, 3병 이상 → 2병 전자개방밸브
- ⑤ **배관·선택밸브·청소장치** — 2상 유동과 방출 말기 침강, 배관 여섯 조항, 분기배관 두 방식, 선택밸브, 청소장치와 청소용 가스 별도 용기, 40 ℃ 이하·3 ㎝·직사광선 회피
- ⑥ **기동·제어·비상전원** — 교차회로, 방출지연스위치, 조작부 0.8~1.5 m, 7병 → 2병, 기동용기 25 ㎫·5 L·6.0 ㎫(대안 1 L·0.6 ㎏·충전비 1.5~1.9), 경보 1분·확성기 25 m, 자동폐쇄의 하부 기준선, 비상전원 20분

6. **웹툰 A·B 1:1 (오늘 20:00 공개분 = 12-16 예습)**
- **A편** — 불꽃 속으로 빨려 든 가루 입자가 열분해로 기체를 뿜는 장면 → 입자 표면에서 라디칼 사슬이 끊기는 장면 → 제3종 입자만 연소면에 유리질 막(메타인산)을 남겨 잔염을 덮는 장면 → 용기 압력이 차오르고 정압작동장치가 설정압에서 문을 열어 30초 안에 방을 구름으로 채우는 장면
- **B편** — 배관 청소장치(퍼지) 누락으로 잔류 분말이 굳어 다음 화재에 가루가 나오지 않는 장면 / 정압작동장치 설정이 어긋나 유동화 전에 주밸브가 열려 가스만 빠져나가고 남은 분말이 덩어리로 배관을 막는 장면 / 하부 통기구를 열어 두어 30초가 끝나기 전에 구름이 빠져나가는 장면
- **주의** — "탄산염 피막"으로 그리면 틀립니다. 피막은 **제3종 인산염의 메타인산 유리질 막**이고, 제1종·제2종은 탄산나트륨·탄산칼륨 잔류물(가루)만 남깁니다.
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
