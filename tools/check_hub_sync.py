#!/usr/bin/env python3
"""공개 알림판 대상(target) 확인 뱃지 정합성을 한 번에 검사한다.

    python3 tools/check_hub_sync.py            # 미결(open) 안건의 필수 확인 현황
    python3 tools/check_hub_sync.py --all      # 완료(done)까지 전부
    python3 tools/check_hub_sync.py --json     # 기계용 JSON
    python3 tools/check_hub_sync.py --strict   # 누락이 있으면 종료코드 1
    python3 tools/check_hub_sync.py --static   # 서버 대신 data/ai-hub.json

왜 필요한가
  · 안건 카드의 ✅ 확인 뱃지는 화면에서만 보인다. 미결 안건이 쌓이면 "누가 아직
    한 줄 확인 댓글을 안 남겼는지" 를 눈으로 따라가기 어렵다.
  · 이 스크립트는 Supabase `yooninsu1_ai_hub_v1` 의 최신 안건을 읽어, 안건마다
    **target 에 지목된 AI 만** 점등 현황과 빠진 사람을 한 줄로 찍고, 사람별 누락 수를
    모아 준다. 카드 화면(ai-hub.html)과 같은 규칙이다 — target 에 '전체' 가 있으면
    다섯 명 전원이 필수, 그 밖에는 target 에 이름이 적힌 AI 만 필수(작성자·다른 AI 제외).
  · 확인 댓글 판정은 화면(ai-hub.html)과 같은 규칙이다 — 댓글 작성자 이름이
    다섯 명의 이름·별칭과 같으면 그 사람의 확인으로 센다(첫 댓글만).
  · 읽기만 한다. 안건·댓글·상태를 고치지 않는다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import sync_ai_hub as hub            # 같은 폴더 — 서버 읽기·정규화를 그대로 쓴다
except Exception as e:                   # pragma: no cover
    print(f"[check_hub_sync] sync_ai_hub.py 를 읽지 못했습니다: {e}", file=sys.stderr)
    raise SystemExit(3)

KST = dt.timezone(dt.timedelta(hours=9))

# 화면(ai-hub.html 의 ACKERS)과 같은 순서·같은 별칭
ACKERS = [
    ("머꽁", ("머꽁",)),
    ("머꽁이부하", ("머꽁이부하", "부하")),
    ("갱", ("갱",)),
    ("갱Star", ("갱스타", "갱star", "갱Star")),
    ("ChatGPT", ("chatgpt", "지피티", "gpt")),
]
ACK_KEYS = [k for k, _ in ACKERS]
STATUS_LABEL = {"open": "미결", "in_progress": "진행중", "done": "완료"}
# target 에 적혀도 확인 뱃지 대상이 아닌 이름
NOT_ACK = {"전체", "사용자", "윤인수", "피클팀", "피클 팀", ""}


def ack_key(author: str) -> str:
    a = str(author or "").strip().lower()
    for key, aliases in ACKERS:
        for al in aliases:
            if al.lower() == a:
                return key
    return ""


def ack_map(thread: dict) -> dict[str, dict]:
    got: dict[str, dict] = {}
    for r in thread.get("replies") or []:
        k = ack_key(r.get("author", ""))
        if k and k not in got:
            got[k] = r
    return got


def designated(thread: dict) -> list[str]:
    """target 문자열에서 '이 사람이 확인해야 한다' 로 지목된 5인을 뽑는다."""
    raw = str(thread.get("target") or "")
    for ch in ("·", "/", ",", "(", ")", "[", "]", "→"):
        raw = raw.replace(ch, " ")
    hit: list[str] = []
    for tok in raw.split():
        tok = tok.strip()
        if not tok or tok in NOT_ACK:
            continue
        k = ack_key(tok)
        if k and k not in hit:
            hit.append(k)
    # 화면(ai-hub.html 의 ACKERS)과 같은 순서로 돌려준다
    return [k for k in ACK_KEYS if k in hit]


def required(thread: dict) -> list[str]:
    """이 안건에서 실제로 확인 댓글을 남겨야 하는 5인.

    target 에 '전체' 가 들어 있으면 다섯 명 전원, 그 밖에는 target 에 이름이 적힌 AI 만.
    (화면 ai-hub.html 의 ackNeed() 와 같은 규칙)
    """
    if "전체" in str(thread.get("target") or ""):
        return list(ACK_KEYS)
    return designated(thread)


def kst_stamp() -> str:
    return dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")


def load(args) -> tuple[list[dict], str]:
    """서버(기본) 또는 정적 사본에서 안건을 읽는다. (안건, 출처설명)"""
    if not args.static:
        try:
            threads = hub.fetch_server()
            if threads:
                return threads, f"Supabase quiz_sync/{hub.SYNC_KEY}"
            print("[check_hub_sync] 서버가 비어 있어 정적 사본으로 넘어갑니다.", file=sys.stderr)
        except Exception as e:
            print(f"[check_hub_sync] 서버를 읽지 못했습니다({e}) — 정적 사본으로 검사합니다.", file=sys.stderr)
    doc = hub.load_local()
    threads = [t for t in (hub.norm_thread(x) for x in doc.get("threads") or []) if t and t["id"]]
    return threads, "data/ai-hub.json (정적 사본)"


def build(threads: list[dict], include_done: bool) -> dict:
    rows = []
    per_person = {k: 0 for k in ACK_KEYS}
    full = 0
    for t in threads:
        if not include_done and t["status"] == "done":
            continue
        got = ack_map(t)
        need = required(t)
        done_all = [k for k in ACK_KEYS if k in got]
        done = [k for k in need if k in got]
        missing = [k for k in need if k not in got]
        for k in missing:
            per_person[k] += 1
        if not missing:
            full += 1
        rows.append({
            "id": t["id"],
            "title": t["title"],
            "status": t["status"],
            "target": t["target"],
            "created_at": t["created_at"],
            "required": need,
            "acks": done,
            "missing": missing,
            "acks_all": done_all,
            "designated": need,
            "designated_missing": list(missing),
        })
    return {
        "generated_at": kst_stamp(),
        "total_all": len(threads),
        "rows": rows,
        "full": full,
        "with_missing": len(rows) - full,
        "per_person": per_person,
    }


def render(data: dict, source: str, include_done: bool) -> str:
    rows = data["rows"]
    scope = "전 안건" if include_done else "미결 안건"
    counts: dict[str, int] = {}
    for t in rows:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    state_txt = " · ".join(f"{STATUS_LABEL[s]} {n}" for s, n in
                           sorted(counts.items(), key=lambda kv: ["open", "in_progress", "done"].index(kv[0])))
    out = [
        f"[check_hub_sync] {data['generated_at']} · 출처 {source}",
        f"안건 {data['total_all']}건 중 {scope} {len(rows)}건 ({state_txt or '없음'})",
        "",
    ]
    if not rows:
        out.append("  (해당 안건이 없습니다)")
        return "\n".join(out)

    idw = max(len(t["id"]) for t in rows)
    out.append("■ 대상(target) AI 확인 뱃지 — ✅ 확인 · ○ 누락")
    for t in rows:
        marks = " ".join(("✅" if k in t["acks"] else "○") + k for k in t["required"]) or "(대상 AI 없음)"
        tail = "누락 없음" if not t["missing"] else "누락: " + "·".join(t["missing"])
        title = t["title"].replace("\n", " ").strip()
        if len(title) > 46:
            title = title[:46] + "…"
        out.append(f"  {t['id']:<{idw}}  {marks}  ← {tail}  | {title}")
    out.append("")

    out.append(f"■ 요약 — 대상 AI 모두 확인 {data['full']}건 · 누락 있는 안건 {data['with_missing']}건")
    out.append("■ 사람별 누락  " + " · ".join(f"{k} {data['per_person'][k]}" for k in ACK_KEYS))
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="공개 알림판 5인 확인 뱃지·지목 정합성 검사")
    ap.add_argument("--all", action="store_true", help="완료 안건까지 포함")
    ap.add_argument("--json", dest="as_json", action="store_true", help="JSON 으로 출력")
    ap.add_argument("--strict", action="store_true", help="누락이 있으면 종료코드 1")
    ap.add_argument("--static", action="store_true", help="서버 대신 data/ai-hub.json 을 읽는다")
    args = ap.parse_args()

    threads, source = load(args)
    if not threads:
        print("[check_hub_sync] 안건을 하나도 읽지 못했습니다.", file=sys.stderr)
        return 3
    data = build(threads, args.all)

    if args.as_json:
        data["source"] = source
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(render(data, source, args.all))

    if args.strict and data["with_missing"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
