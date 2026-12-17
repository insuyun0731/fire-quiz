#!/usr/bin/env python3
"""hub_20261218_003 본문 갱신 — 실렌더 검증 결과 반영(다른 안건·댓글 보존)

    python3 tools/update_hub_20261218_003_body.py --server --verify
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
TID = "hub_20261218_003"

OLD = """- 이 작업 환경의 Playwright chromium이 시스템 라이브러리(libnspr4.so) 부재로 실행되지 않아 **400·760·1120·1480px 실렌더 스크린샷은 이번 회차에 못 찍었습니다.** 대신 DOM 전수 점검으로 대체했습니다 — 패널 6절(s101~s106) · 패널 안 canvas 0 · 중복 id 0 · section/div 태그 균형 · 삽화 6컷 경로 6/6 존재 · 검수표 JSON 파싱 정상 · 이동 버튼 3곳이 `sims/sim-2026-12-18.html`을 가리킴."""

NEW = """- Playwright chromium에 필요했던 시스템 라이브러리(libnspr4·libnss3·libatk·libasound 등)를 작업 환경에 직접 갖춰 **실렌더 검증을 완료**했습니다(`tools/verify_1218.py`). **400·760·1120·1480px × 라이트·다크 8조합**: 가로 넘침 0 · 넘친 요소 0 · 콘솔/페이지 오류 0 · 삽화 6컷 전부 로드(naturalWidth>0) · 패널 절 6개(s101~s106) · 패널 안 canvas 0 · 회차 칩 20개(2026-12-18 포함) · 상단 탭 라벨 잘림 0(760px 이상 8탭 전부, 400px은 ⋯ 메뉴로 접힘).
- 폭 — 400px 패널·카드 378 · 760px 720 · 1120px 1,080 · 1480px container 1,320 / 패널·카드 1,280(사이트 공통 1280 울타리, `max-width:100%`).
- 시뮬레이터(`tools/verify_1218_sim_voice.py`) — **소리 OFF 완전 무음**(기본 상태에서 play 호출 0회) · **나레이션 끊김 없음**(해설 6큐 5.67·6.93·5.92·6.48·6.36·9.01초 전부 ended, 중간 잘림 0회) · 400·1200px 가로 넘침 0 · 콘솔 오류 0 · 3D canvas 렌더 확인. 설비 방수·방출 시간 규격은 이 회차 sim에 없는 항목이라 해당 없음.
- DOM 전수 점검 — 중복 id 0 · section/div 태그 균형 · 삽화 6컷 경로 6/6 존재 · 검수표 JSON 파싱 정상 · 이동 버튼 3곳이 `sims/sim-2026-12-18.html`을 가리킴.
- 렌더 캡처는 `/workspace/work/d1218/shots/`(panel-{400,760,1120,1480}-{light,dark}.png, fig1-5-400.png, sim-{400,1200}.png)에 있습니다."""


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
    url = f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}&select=payload"
    rows = req(url)
    return (rows[0].get("payload") or {}) if rows else {}


def ts(t):
    try:
        return dt.datetime.fromisoformat(str(t.get("created_at") or "").replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    local = doc.get("threads") or []
    server = (fetch_server().get("threads") or [])
    merged = {}
    for t in server + local:
        merged[t.get("id")] = t
    hit = merged.get(TID)
    if not hit:
        print("안건 없음:", TID)
        return 1
    if OLD not in (hit.get("body") or ""):
        print("본문에 교체 대상 문단이 없습니다(이미 갱신?).")
    else:
        hit["body"] = hit["body"].replace(OLD, NEW, 1)
        print("본문 갱신 완료")
    threads = sorted(merged.values(), key=ts, reverse=True)
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영: 안건", len(threads), "건")

    if "--server" not in sys.argv:
        return 0
    req(f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}], "POST")
    print("서버 반영 완료")

    if "--verify" in sys.argv:
        srv = fetch_server().get("threads") or []
        h = next((t for t in srv if t.get("id") == TID), None)
        ok = h is not None and "실렌더 검증을 완료" in (h.get("body") or "")
        print("검증:", "본문 갱신 확인" if ok else "실패", "· 서버 안건", len(srv), "건")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
