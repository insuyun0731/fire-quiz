#!/usr/bin/env python3
# ============================================================
#  tools/memory_manager.py — 소방기술사 AI 장기기억 v1
# ------------------------------------------------------------
#  저장 위치 세 곳을 한 몸으로 다룬다.
#    1) Supabase  quiz_sync  · sync_key = yooninsu1_study_memory_v1
#    2) 저장소     data/ai-memory.json          (정본, 커밋)
#    3) 저장소     data/AI-MEMORY.md            (사람·AI가 읽는 사본, 커밋)
#       이력       data/ai-memory-history.jsonl (고친 옛 버전 보존, 커밋)
#
#  쓰기는 머꽁(단일 병합자)만 한다. 다른 피클은 propose 로 큐에 넣는다.
#
#  명령
#    seed            Supabase 실데이터 + notes.md + tools/memory_seeds.json 로 초기 기억을 만든다
#    sync-pull       Supabase → data/ai-memory.json + AI-MEMORY.md
#    sync-push       data/ai-memory.json → Supabase (서버가 그새 바뀌었으면 중단)
#    propose         제안 큐(proposals[])에 한 건 추가
#    merge           대기 제안을 정본에 병합 (같은 id 는 rev++ 하고 옛 버전은 이력에 보존)
#    correct         오류 정정 — before/after/reason/evidence + correction 레코드
#    export-context  출제·교안·라디오·웹툰 AI가 읽는 요약(prompt|json)
#    list / validate
#
#  정책
#    · fact       신뢰도 1.0, 근거 2건 이상 → active. 아니면 review.
#    · inference  0.5~0.9, review_after 필수. 근거 2건 미만 → review.
#    · preference 신뢰도 1.0, 근거 2건 이상 → active. 아니면 review.
#    · correction 승인자(approved_by)와 근거가 있어야 한다.
#    · status=review 레코드는 export-context 의 '사용 금지' 칸에만 나간다.
# ============================================================
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
STORE_PATH = DATA_DIR / "ai-memory.json"
MD_PATH = DATA_DIR / "AI-MEMORY.md"
HISTORY_PATH = DATA_DIR / "ai-memory-history.jsonl"
SEEDS_PATH = ROOT / "tools" / "memory_seeds.json"

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://rodxhpayhngqnovhkvdu.supabase.co")
SUPABASE_KEY = os.environ.get(
    "SUPABASE_KEY", "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
)
SYNC_KEY = os.environ.get("MEMORY_SYNC_KEY", "yooninsu1_study_memory_v1")
TABLE = "quiz_sync"

KST = _dt.timezone(_dt.timedelta(hours=9))
KINDS = ("fact", "inference", "preference", "correction")
STATUSES = ("active", "review", "superseded", "retired")
REQUIRED_FIELDS = (
    "id", "kind", "topic", "title", "body", "evidence", "confidence",
    "status", "rev", "supersedes", "source_agent", "valid_from", "review_after",
)


# ────────────────────────────────────────────── 공통 도우미
def now_iso() -> str:
    return _dt.datetime.now(KST).replace(microsecond=0).isoformat()


def today_iso() -> str:
    return _dt.datetime.now(KST).date().isoformat()


def days_after(n: int, base: str | None = None) -> str:
    d = _dt.date.fromisoformat(base) if base else _dt.date.fromisoformat(today_iso())
    return (d + _dt.timedelta(days=n)).isoformat()


def parse_ts(value: str) -> _dt.datetime:
    """Supabase timestamptz(…Z / +00:00)를 KST datetime으로."""
    v = str(value or "").replace("Z", "+00:00")
    d = _dt.datetime.fromisoformat(v)
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    return d.astimezone(KST)


def slug(text: str) -> str:
    s = str(text or "").strip()
    s = re.sub(r"[\s/·,\(\)\[\]{}:;'\"→]+", "-", s)
    s = re.sub(r"[^0-9A-Za-z가-힣._-]", "", s)
    s = re.sub(r"-{2,}", "-", s).strip("-._")
    return s.lower() or "x"


def mem_id(kind: str, topic: str) -> str:
    return f"mem_{kind}_{slug(topic)}"


def unique_id(store: dict, base: str) -> str:
    ids = {r["id"] for r in store.get("records", [])}
    if base not in ids:
        return base
    n = 2
    while f"{base}-{n}" in ids:
        n += 1
    return f"{base}-{n}"


def dedupe(items) :
    out, seen = [], set()
    for it in items or []:
        s = str(it).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def evidence_count(record: dict) -> int:
    ev = record.get("evidence")
    return len(dedupe(ev)) if isinstance(ev, list) else 0


def load_json(path: Path, default=None):
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    tmp.replace(path)


def append_history(entry: dict) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def ensure_seed_history(store: dict) -> None:
    """이력 파일이 없으면 시드 기준점과 이미 반영된 정정을 한 번 적어 둔다."""
    if HISTORY_PATH.exists():
        return
    append_history({
        "at": now_iso(), "action": "seed", "storeRev": store.get("storeRev"),
        "records": len(store.get("records", [])), "note": "initial seed",
    })
    for c in store.get("corrections", []):
        append_history({
            "at": c.get("at"), "action": "import-correction", "record_id": c.get("record_id"),
            "before": c.get("before"), "after": c.get("after"),
            "reason": c.get("reason"), "approved_by": c.get("approved_by"),
        })


# ────────────────────────────────────────────── 레코드 생성·검사
def decide_status(kind: str, confidence: float, evidence, review_after) -> str:
    n = len(dedupe(evidence))
    if kind not in KINDS:
        raise ValueError(f"알 수 없는 kind: {kind}")
    if kind == "fact" and float(confidence) < 1.0:
        return "review"
    if kind == "preference" and float(confidence) < 1.0:
        return "review"
    if n < 2:
        return "review"
    if kind == "inference":
        if not (0.5 <= float(confidence) <= 0.9):
            return "review"
        if not review_after:
            return "review"
    if kind == "correction":
        return "review"  # correct 명령을 거쳐야 active 가 된다
    return "active"


def make_record(
    kind: str,
    topic: str,
    title: str,
    body: str,
    evidence,
    confidence: float = 1.0,
    source_agent: str = "memory_seed",
    valid_from: str | None = None,
    review_after: str | None = None,
    supersedes: str | None = None,
    status: str | None = None,
    rid: str | None = None,
) -> dict:
    ev = dedupe(evidence)
    if kind == "inference" and not review_after:
        review_after = days_after(14)
    rec = {
        "id": rid or mem_id(kind, topic),
        "kind": kind,
        "topic": topic,
        "title": title,
        "body": body,
        "evidence": ev,
        "confidence": round(float(confidence), 2),
        "status": status or decide_status(kind, confidence, ev, review_after),
        "rev": 1,
        "supersedes": supersedes,
        "source_agent": source_agent,
        "valid_from": valid_from or today_iso(),
        "review_after": review_after,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    return rec


def validate_store(store: dict, fix: bool = False) -> list[str]:
    """문제 목록을 돌려준다. fix=True 면 status/review_after 를 정책에 맞게 고친다."""
    problems: list[str] = []
    if not isinstance(store, dict) or not isinstance(store.get("records"), list):
        return ["store.records 가 리스트가 아닙니다"]
    seen = set()
    for rec in store["records"]:
        rid = rec.get("id", "?")
        missing = [k for k in REQUIRED_FIELDS if k not in rec]
        if missing:
            problems.append(f"{rid}: 필수 필드 없음 {missing}")
        if rid in seen:
            problems.append(f"{rid}: id 중복")
        seen.add(rid)
        if rec.get("kind") not in KINDS:
            problems.append(f"{rid}: kind={rec.get('kind')!r}")
        if rec.get("status") not in STATUSES:
            problems.append(f"{rid}: status={rec.get('status')!r}")
        if not isinstance(rec.get("evidence"), list):
            problems.append(f"{rid}: evidence 가 리스트가 아님")
        n = evidence_count(rec)
        if rec.get("kind") in ("fact", "preference") and rec.get("confidence") != 1.0:
            problems.append(f"{rid}: {rec['kind']} 인데 신뢰도 {rec.get('confidence')}")
        if n < 2 and rec.get("status") == "active":
            problems.append(f"{rid}: 근거 {n}건인데 active")
            if fix:
                rec["status"] = "review"
        if rec.get("kind") == "inference":
            if not rec.get("review_after") and fix:
                rec["review_after"] = days_after(14, rec.get("valid_from") or today_iso())
            if not rec.get("review_after"):
                problems.append(f"{rid}: inference 인데 review_after 없음")

    # 상충: 같은 topic·kind 의 active fact 중 제목이 같고 본문이 다르면 충돌
    buckets: dict[tuple, list] = {}
    for rec in store["records"]:
        if rec.get("status") != "active" or rec.get("kind") != "fact":
            continue
        key = (rec.get("topic"), re.sub(r"\s+", "", str(rec.get("title"))))
        buckets.setdefault(key, []).append(rec)
    for key, group in buckets.items():
        bodies = {re.sub(r"\s+", "", str(r.get("body"))) for r in group}
        if len(group) > 1 and len(bodies) > 1:
            ids = ", ".join(r["id"] for r in group)
            problems.append(f"상충 의심({key[0]}): {ids}")
            if fix:
                for r in group:
                    r["status"] = "review"

    # 정정 이력 참조
    for cor in store.get("corrections", []):
        if cor.get("record_id") and cor["record_id"] not in seen:
            problems.append(f"correction {cor.get('id')}: record_id {cor['record_id']} 없음")
        for f in ("before", "after", "reason", "approved_by", "at"):
            if not cor.get(f):
                problems.append(f"correction {cor.get('id')}: {f} 비어 있음")
    return problems


def summarize(store: dict) -> dict:
    records = store.get("records", [])
    by_kind, by_status = {}, {}
    for r in records:
        by_kind[r.get("kind")] = by_kind.get(r.get("kind"), 0) + 1
        by_status[r.get("status")] = by_status.get(r.get("status"), 0) + 1
    return {
        "records": len(records),
        "by_kind": by_kind,
        "by_status": by_status,
        "corrections": len(store.get("corrections", [])),
        "proposals_pending": sum(
            1 for p in store.get("proposals", []) if p.get("status") == "pending"
        ),
    }


# ────────────────────────────────────────────── Supabase
def _headers() -> dict:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": "Bearer " + SUPABASE_KEY,
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=representation",
    }


def fetch_row(key: str = SYNC_KEY) -> tuple[dict | None, str | None]:
    url = (
        f"{SUPABASE_URL}/rest/v1/{TABLE}?sync_key=eq.{urllib.parse.quote(key)}"
        "&select=payload,updated_at"
    )
    req = urllib.request.Request(url, headers=_headers(), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            rows = json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (404, 406):
            return None, None
        raise
    if not isinstance(rows, list) or not rows:
        return None, None
    return rows[0].get("payload"), rows[0].get("updated_at")


def put_row(payload: dict, key: str = SYNC_KEY) -> str:
    url = f"{SUPABASE_URL}/rest/v1/{TABLE}?on_conflict=sync_key"
    body = json.dumps([{"sync_key": key, "payload": payload}], ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=_headers(), method="POST")
    with urllib.request.urlopen(req, timeout=25) as res:
        res.read()
    _, updated_at = fetch_row(key)
    return updated_at or ""


def strapi_get(key: str) -> dict | None:
    payload, _ = fetch_row(key)
    return payload


# ────────────────────────────────────────────── 시드: 실데이터 파싱
def _active_items(payload: dict) -> list[tuple[str, dict]]:
    deleted = payload.get("deleted") if isinstance(payload.get("deleted"), dict) else {}
    out = []
    for kind in ("wrong", "confused"):
        for it in payload.get(kind) or []:
            if not isinstance(it, dict):
                continue
            key, iid = it.get("key"), it.get("id")
            if key is not None and f"{kind}:{key}" in deleted:
                continue
            if iid is not None and f"{kind}:{iid}" in deleted:
                continue
            out.append((kind, it))
    return out


def _topic_of(ref: str) -> tuple[str, str]:
    r = str(ref or "").strip()
    for pre in ("복습 · ", "응용 · "):
        if r.startswith(pre):
            r = r[len(pre):]
    seg = [s.strip() for s in r.split("·") if s.strip()]
    name = re.sub(r"\([^)]*\)", "", seg[0]).strip() if seg else "기타"
    detail = seg[1] if len(seg) > 1 else ""
    return name or "기타", detail


def derive_weaknesses(pairs: list[tuple[dict, str, str]]) -> tuple[list[dict], list[dict]]:
    """pairs = [(payload, 화면이름, sync_key)]. 두 화면의 같은 주제는 한 레코드로 합친다."""
    active, review = [], []
    groups: dict[str, dict] = {}
    for payload, page, payload_key in pairs:
        for kind, it in _active_items(payload):
            topic, detail = _topic_of(it.get("ref"))
            g = groups.setdefault(topic, {"n": 0, "details": {}, "evidence": [], "kinds": {}, "pages": {}, "rounds": set()})
            g["n"] += 1
            g["pages"][page] = g["pages"].get(page, 0) + 1
            if detail:
                g["details"][detail] = g["details"].get(detail, 0) + 1
            g["kinds"][kind] = g["kinds"].get(kind, 0) + 1
            if it.get("round"):
                g["rounds"].add(it["round"])
            key = it.get("key") or it.get("id")
            g["evidence"].append(f"quiz:{payload_key}/{kind}:{key}")

    for topic, g in sorted(groups.items(), key=lambda kv: -kv[1]["n"]):
        details = sorted(g["details"].items(), key=lambda kv: -kv[1])[:3]
        page_txt = " · ".join(f"{p} {n}건" for p, n in g["pages"].items())
        body = (
            f"{page_txt}(오답 {g['kinds'].get('wrong', 0)}·헷갈림 {g['kinds'].get('confused', 0)}). "
            + ("자주 걸린 세부: " + ", ".join(f"{d} {c}건" for d, c in details) + ". " if details else "")
            + "같은 값을 다른 각도로 다시 물을 때 우선 대상."
        )
        conf = round(min(0.9, 0.6 + 0.05 * min(g["n"], 6)), 2)
        rec = make_record(
            "inference",
            topic,
            f"{topic} 취약 — 누적 {g['n']}건",
            body,
            g["evidence"][:10],
            confidence=conf,
            source_agent="memory_seed:quiz_sync",
            review_after=days_after(14),
        )
        rec["count"] = g["n"]
        if g["n"] >= 2:
            active.append(rec)
        else:
            rec["status"] = "review"
            review.append(rec)

    # 헷갈림 함정: 같은 ref 가 두 회차 이상이면 durable trap 으로 active
    traps: dict[str, dict] = {}
    for payload, page, payload_key in pairs:
        for kind, it in _active_items(payload):
            if kind != "confused":
                continue
            ref = str(it.get("ref") or "").strip()
            t = traps.setdefault(ref, {"rounds": set(), "trap": it.get("trap") or "", "evidence": []})
            if it.get("round"):
                t["rounds"].add(it["round"])
            key = it.get("key") or it.get("id")
            t["evidence"].append(f"quiz:{payload_key}/confused:{key}")
    for ref, t in traps.items():
        if len(t["rounds"]) < 2:
            continue
        topic, detail = _topic_of(ref)
        topic_full = f"{topic} · {detail}" if detail else topic
        rec = make_record(
            "inference",
            topic_full,
            f"반복 함정 — {detail or topic}",
            (t["trap"] or "같은 함정이 여러 회차에 반복됨.") + f" (회차: {', '.join(sorted(t['rounds']))})",
            t["evidence"][:8],
            confidence=0.8,
            source_agent="memory_seed:quiz_sync",
            review_after=days_after(21),
        )
        rec["count"] = len(t["evidence"])
        active.append(rec)
    return active, review


def derive_ai_requests(payload: dict) -> tuple[list[dict], list[dict]]:
    active, review = [], []
    reqs = [r for r in (payload or {}).get("requests", []) if isinstance(r, dict)]
    aset = [r for r in reqs if re.search(r"ASET|RSET", json.dumps(r, ensure_ascii=False))]
    if len(aset) >= 2:
        ev = [f"ai_request:{r.get('id')} ({r.get('round')} Q{r.get('q_num')}, 내 답 {r.get('my_answer')!r})" for r in aset]
        active.append(make_record(
            "inference",
            "피난공학 · ASET/RSET",
            "ASET·RSET 방향 혼동이 반복됨",
            "ASET(건물이 버티는 시간)와 RSET(사람이 쓰는 시간)의 방향을 뒤집는 답이 두 번 나왔다. "
            "문장이 '위험한계에 도달'이면 ASET, '감지·경보+피난개시+이동을 더한다'면 RSET으로 갈라 설명해야 한다.",
            ev[:6],
            confidence=0.85,
            source_agent="memory_seed:ai_explain_requests",
            review_after=days_after(14),
        ))
    blanks = [r for r in reqs if not str(r.get("my_answer") or "").strip()]
    for r in blanks[:2]:
        review.append(make_record(
            "inference",
            f"{r.get('round')} · 빈칸 미입력",
            f"{r.get('round')} Q{r.get('q_num')} 답을 비워 제출",
            "해설을 요청한 문항인데 답이 비어 있었다. 모르는 것인지 시간이 없었던 것인지 이 데이터만으로는 가를 수 없다.",
            [f"ai_request:{r.get('id')} (my_answer 빈칸)"],
            confidence=0.55,
            source_agent="memory_seed:ai_explain_requests",
            review_after=days_after(7),
        ))
    return active, review


def derive_tracker(payload: dict) -> tuple[list[dict], list[dict]]:
    active, review = [], []
    if not isinstance(payload, dict):
        return active, review
    exam = payload.get("exam") or {}
    if exam.get("date"):
        active.append(make_record(
            "fact",
            "시험 목표",
            f"{exam.get('label')} — {exam.get('date')}",
            f"목표 시험은 {exam.get('label')}이고 시험일은 {exam.get('date')}이다. 홈 화면 D-day 기준값과 같다.",
            [f"study_tracker:exam.date={exam.get('date')}", "code:home.html EXAM_FALLBACK(2027-05-22)", "notes:제142회 필기 2027-05-22"],
            confidence=1.0,
            source_agent="memory_seed:study_tracker",
        ))
    entries = payload.get("entries") or {}
    if isinstance(entries, dict) and entries:
        days = sorted(entries)[-4:]
        mins = [(k, int((entries[k] or {}).get("minutes", 0) or 0)) for k in days]
        low = [m for _, m in mins if m < 60]
        ev = [f"study_tracker:entries.{k}={m}분" for k, m in mins] + ["code:home.html 일일 목표 120분(월 목표 없음)"]
        rec = make_record(
            "inference",
            "공부 리듬",
            "최근 공부시간이 하루 목표에 못 미침",
            "최근 기록: " + ", ".join(f"{k} {m}분" for k, m in mins) +
            f". 60분 미만인 날이 {len(low)}일. 16:00 확인 전화 기준(60분)과 홈 목표(120분) 사이에 있다.",
            ev[:6],
            confidence=0.8,
            source_agent="memory_seed:study_tracker",
            review_after=days_after(7),
        )
        active.append(rec)
    return active, review


def derive_notes(notes_text: str, rounds: list[dict]) -> list[dict]:
    """notes.md 의 회차 머리글에서 최근 출제 이력을 사실로 만든다."""
    found = re.findall(r"^## (\d{4}-\d{2}-\d{2}[^\n]*)", notes_text, flags=re.M)
    heads = list(dict.fromkeys(h.strip() for h in found))
    recent = heads[-5:]
    if not recent:
        return []
    hist = ", ".join(
        f"{r.get('round')} {r.get('score')}/{r.get('total')}"
        for r in sorted(rounds, key=lambda x: x.get("ts") or 0)[-3:] if r.get("round")
    )
    return [make_record(
        "fact",
        "출제 이력",
        "최근 출제 회차·주제",
        "최근 회차: " + " | ".join(recent) + (f". 최근 응시: {hist}" if hist else ""),
        ["notes:notes.md 회차 머리글 " + ", ".join(h[:10] for h in heads[-5:]),
         "quiz:yooninsu1_fire_quiz_v1/history 최근 회차"],
        confidence=1.0,
        source_agent="memory_seed:notes.md",
    )]


def build_seed(source: dict[str, dict]) -> dict:
    """source = {sync_key: payload}. 실데이터에서 기억을 뽑고 큐레이션 시드를 얹는다."""
    quiz = source.get("yooninsu1_fire_quiz_v1") or {}
    pe = source.get("yooninsu1_fire_pe_v1") or {}
    store = {
        "v": 1,
        "updatedAt": now_iso(),
        "storeRev": 0,
        "baseUpdatedAt": None,
        "meta": {
            "owner": "윤인수 (@yooninsu1)",
            "steward": "머꽁 (main, 단일 병합자)",
            "supabase": {"url": SUPABASE_URL, "table": TABLE, "sync_key": SYNC_KEY},
            "generator": "tools/memory_manager.py",
            "policy": {
                "fact": "신뢰도 1.0 + 근거 2건 이상",
                "inference": "신뢰도 0.5~0.9 + review_after, 근거 2건 이상",
                "preference": "사용자 확정 1.0 + 근거 2건 이상",
                "review": "근거 부족·상충 — 생성에 사용 금지",
            },
        },
        "records": [],
        "corrections": [],
        "proposals": [],
    }

    # 1) 큐레이션 시드 (사용자 지시·원문 확인분)
    seeds = load_json(SEEDS_PATH, {"records": [], "corrections": []}) or {}
    for s in seeds.get("records", []):
        rec = make_record(
            s["kind"], s["topic"], s["title"], s["body"], s.get("evidence", []),
            confidence=s.get("confidence", 1.0),
            source_agent=s.get("source_agent", "memory_seed:curated"),
            valid_from=s.get("valid_from"),
            review_after=s.get("review_after"),
            supersedes=s.get("supersedes"),
            status=s.get("status"),
            rid=s.get("id"),
        )
        store["records"].append(rec)

    # 2) 실데이터에서 뽑은 취약점·함정·요청·리듬·이력
    a, r = derive_weaknesses([
        (quiz, "화안기", "yooninsu1_fire_quiz_v1"),
        (pe, "기술사", "yooninsu1_fire_pe_v1"),
    ])
    store["records"].extend(a)
    store["records"].extend(r)
    a, r = derive_ai_requests(source.get("yooninsu1_ai_explain_requests_v1") or {})
    store["records"].extend(a + r)
    a, r = derive_tracker(source.get("yooninsu1_study_tracker_v1") or {})
    store["records"].extend(a + r)

    notes_text = ""
    try:
        notes_text = (ROOT / "notes.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        pass
    store["records"].extend(derive_notes(notes_text, (quiz.get("history") or []) + (pe.get("history") or [])))

    # 3) id 중복 정리
    used = set()
    for rec in store["records"]:
        base = rec["id"]
        if base in used:
            rec["id"] = unique_id(store, base)
        used.add(rec["id"])

    # 4) 이미 반영된 정정 이력 가져오기 (notes.md·study.html 에서 확인된 것)
    for c in seeds.get("corrections", []):
        rec = next((r for r in store["records"] if r["id"] == c["record_id"]), None)
        if not rec:
            continue
        store["corrections"].append({
            "id": c.get("id") or f"cor_{slug(c['record_id'])}",
            "record_id": rec["id"],
            "before": c["before"],
            "after": c["after"],
            "reason": c["reason"],
            "evidence": dedupe(c.get("evidence", [])),
            "approved_by": c["approved_by"],
            "at": c.get("at") or now_iso(),
            "rev": rec["rev"],
            "applied": "already-reflected",
        })

    store["meta"]["counts"] = summarize(store)
    problems = validate_store(store)
    if problems:
        raise SystemExit("시드 검증 실패:\n  - " + "\n  - ".join(problems))
    return store


def read_source(args) -> dict[str, dict]:
    if args.from_file:
        doc = load_json(Path(args.from_file))
        if doc is None:
            raise SystemExit(f"파일을 읽을 수 없습니다: {args.from_file}")
        if isinstance(doc, dict) and isinstance(doc.get("rows"), list):
            return {r["sync_key"]: r["payload"] for r in doc["rows"]}
        if isinstance(doc, list):
            return {r["sync_key"]: r["payload"] for r in doc}
        if isinstance(doc, dict):
            return doc
        raise SystemExit("소스 형식을 알 수 없습니다 (quiz_sync rows 또는 {sync_key: payload})")
    keys = [
        "yooninsu1_fire_quiz_v1", "yooninsu1_fire_pe_v1",
        "yooninsu1_ai_explain_requests_v1", "yooninsu1_study_tracker_v1",
    ]
    out = {}
    for k in keys:
        p, _ = fetch_row(k)
        if p is None:
            raise SystemExit(f"Supabase 에서 {k} 행을 읽지 못했습니다")
        out[k] = p
    return out


# ────────────────────────────────────────────── MD 사본
def _fmt_evidence(ev: list) -> str:
    return "; ".join(dedupe(ev))


def render_md(store: dict) -> str:
    s = summarize(store)
    recs = store.get("records", [])
    lines = [
        "# 🧠 소방기술사 AI 장기기억 (AI-MEMORY)",
        "",
        f"> 사람: {store.get('meta', {}).get('owner', '윤인수')} · 관리: 머꽁(단일 병합자) "
        f"· 저장: Supabase `quiz_sync` / `{SYNC_KEY}`",
        f"> 갱신: {store.get('updatedAt')} · storeRev {store.get('storeRev')} "
        f"· 레코드 {s['records']} (active {s['by_status'].get('active', 0)} / review {s['by_status'].get('review', 0)}) "
        f"· 정정 {s['corrections']} · 대기 제안 {s['proposals_pending']}",
        "> 이 파일은 `tools/memory_manager.py` 가 만든 사본입니다. 직접 고치지 말고 `propose`/`correct` 를 쓰세요.",
        "",
    ]
    sections = [
        ("1. 반드시 지킬 제작 규칙", "preference"),
        ("2. 확인된 사실", "fact"),
        ("3. 취약점·추론 (신뢰도·유효기간 확인)", "inference"),
    ]
    for title, kind in sections:
        lines.append(f"## {title}")
        group = [r for r in recs if r.get("kind") == kind and r.get("status") == "active"]
        if not group:
            lines += ["", "_없음_", ""]
            continue
        lines.append("")
        for r in group:
            conf = r.get("confidence")
            extra = f" · 유효 {r.get('review_after')}" if r.get("review_after") else ""
            lines.append(f"- **[{r['id']}] {r['title']}** — 신뢰도 {conf}{extra}")
            lines.append(f"  - {str(r.get('body', '')).strip()}")
            lines.append(f"  - 근거: {_fmt_evidence(r.get('evidence', []))}")
        lines.append("")

    lines.append("## 4. 정정 이력")
    lines.append("")
    if not store.get("corrections"):
        lines += ["_없음_", ""]
    for c in store.get("corrections", []):
        lines.append(f"- **{c.get('id')}** ({c.get('at')}, 승인 {c.get('approved_by')})")
        lines.append(f"  - 이전: {c.get('before')}")
        lines.append(f"  - 현재: {c.get('after')}")
        lines.append(f"  - 이유: {c.get('reason')}")
        lines.append(f"  - 근거: {_fmt_evidence(c.get('evidence', []))}")
    lines.append("")

    review = [r for r in recs if r.get("status") == "review"]
    lines.append("## 5. 검토 대기 — 생성에 쓰지 않음 (review)")
    lines.append("")
    if not review:
        lines += ["_없음_", ""]
    for r in review:
        lines.append(f"- [{r['id']}] {r['title']} — 근거 {evidence_count(r)}건, 신뢰도 {r.get('confidence')}")
        lines.append(f"  - {str(r.get('body', '')).strip()[:300]}")
    lines.append("")

    lines.append("## 6. 제안 대기 (proposals)")
    lines.append("")
    pending = [p for p in store.get("proposals", []) if p.get("status") == "pending"]
    if not pending:
        lines += ["_없음_", ""]
    for p in pending:
        lines.append(f"- [{p.get('id')}] ({p.get('source_agent')}) {p.get('title')} — {p.get('topic')}")
        lines.append(f"  - {p.get('body')}")
    lines.append("")
    lines.append("---")
    lines.append("생성용 요약: `python3 tools/memory_manager.py export-context --format prompt`")
    lines.append("")
    return "\n".join(lines)


def save_store(store: dict, write_md: bool = True) -> None:
    write_json(STORE_PATH, store)
    if write_md:
        MD_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = MD_PATH.with_suffix(".md.tmp")
        tmp.write_text(render_md(store), encoding="utf-8")
        tmp.replace(MD_PATH)


def load_store(required: bool = True) -> dict | None:
    store = load_json(STORE_PATH)
    if store is None and required:
        raise SystemExit("data/ai-memory.json 이 없습니다. 먼저 `seed` 또는 `sync-pull` 을 실행하세요.")
    return store


# ────────────────────────────────────────────── 정정
def apply_correction(
    store: dict,
    record_id: str,
    before: str,
    after: str,
    reason: str,
    evidence,
    approved_by: str,
    at: str | None = None,
    reflect: bool = True,
) -> str:
    rec = next((r for r in store.get("records", []) if r["id"] == record_id), None)
    if not rec:
        raise SystemExit(f"정정 대상 레코드가 없습니다: {record_id}")
    if not (before and after and reason and approved_by):
        raise SystemExit("정정에는 before·after·reason·approved_by 가 모두 필요합니다")
    if len(dedupe(evidence)) < 2:
        raise SystemExit("정정에는 근거가 2건 이상 필요합니다")

    at = at or now_iso()
    append_history({
        "at": at, "action": "correct", "record_id": rec["id"], "rev": rec["rev"],
        "before": rec, "note": f"{before} → {after}",
    })
    rec["rev"] = int(rec.get("rev", 1)) + 1
    rec["updated_at"] = at
    corr_id = f"cor_{slug(record_id.split('mem_')[-1])}_{len(store.get('corrections', [])) + 1}"
    entry = {
        "id": corr_id,
        "record_id": rec["id"],
        "before": before,
        "after": after,
        "reason": reason,
        "evidence": dedupe(evidence),
        "approved_by": approved_by,
        "at": at,
        "rev": rec["rev"],
    }

    if reflect:
        # 옛 레코드는 superseded 로 남기고, 정정된 내용을 담은 correction 레코드를 새로 만든다.
        rec["status"] = "superseded"
        new_rec = make_record(
            "correction",
            rec["topic"],
            f"정정: {rec['title']}",
            f"{before} → {after}. {reason}",
            dedupe(list(evidence) + rec.get("evidence", [])[:2]),
            confidence=1.0,
            source_agent="memory_manager:correct",
            supersedes=rec["id"],
            status="active",
        )
        new_rec["id"] = unique_id(store, new_rec["id"])
        store["records"].append(new_rec)
        entry["new_record"] = new_rec["id"]
        entry["applied"] = "new-record"
    else:
        entry["applied"] = "already-reflected"
    store.setdefault("corrections", []).append(entry)
    return corr_id


# ────────────────────────────────────────────── 명령들
def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def cmd_seed(args) -> int:
    source = read_source(args)
    store = build_seed(source)
    save_store(store)
    ensure_seed_history(store)
    s = summarize(store)
    print(f"시드 완료 — 레코드 {s['records']}건 (active {s['by_status'].get('active', 0)}, review {s['by_status'].get('review', 0)})")
    print(f"  종류: {s['by_kind']}")
    print(f"  정정 이력: {s['corrections']}건 · 제안 대기: {s['proposals_pending']}건")
    print(f"  저장: {_display_path(STORE_PATH)} / {_display_path(MD_PATH)}")
    return 0


def cmd_sync_pull(args) -> int:
    payload, updated_at = fetch_row(args.key)
    if payload is None:
        raise SystemExit(f"Supabase 에 {args.key} 행이 없습니다")
    if not isinstance(payload.get("records"), list):
        raise SystemExit("행 payload 에 records 가 없습니다 — 장기기억 행이 아닙니다")
    payload["baseUpdatedAt"] = updated_at
    save_store(payload)
    s = summarize(payload)
    print(f"pull 완료 — 서버 {updated_at} · 레코드 {s['records']}건 (active {s['by_status'].get('active', 0)})")
    return 0


def cmd_sync_push(args) -> int:
    store = load_store()
    problems = validate_store(store)
    if problems:
        raise SystemExit("검증 실패 — push 하지 않았습니다:\n  - " + "\n  - ".join(problems))
    server, server_at = fetch_row(args.key)
    if server is not None and store.get("baseUpdatedAt") and server_at != store.get("baseUpdatedAt") and not args.force:
        raise SystemExit(
            "서버가 그새 바뀌었습니다 — push 중단.\n"
            f"  내 기준: {store.get('baseUpdatedAt')}\n  서버: {server_at}\n"
            "  `sync-pull` 로 맞춘 뒤 다시 push 하거나, 정말 덮어쓸 때만 --force."
        )
    store["storeRev"] = int(store.get("storeRev") or 0) + 1
    store["updatedAt"] = now_iso()
    store["meta"]["counts"] = summarize(store)
    if args.dry_run:
        print(f"[dry-run] storeRev {store['storeRev']} · 레코드 {summarize(store)['records']}건 — push 하지 않음")
        return 0
    new_at = put_row(store, args.key)
    store["baseUpdatedAt"] = new_at
    save_store(store)
    s = summarize(store)
    print(f"push 완료 — {args.key} · 서버 {new_at} · storeRev {store['storeRev']} · 레코드 {s['records']}건")
    return 0


def cmd_propose(args) -> int:
    store = load_store()
    evidence = []
    for e in args.evidence or []:
        evidence += [x for x in re.split(r"\s*;;\s*", e) if x.strip()]
    if len(dedupe(evidence)) < 1:
        raise SystemExit("--evidence 를 1건 이상 주세요 (2건 미만이면 검토 대기로 들어갑니다)")
    if args.kind == "correction" and not args.approved_by:
        raise SystemExit("correction 제안에는 --approved-by 가 필요합니다")
    if args.kind == "correction" and not (args.record_id and args.before and args.after):
        raise SystemExit("correction 제안에는 --record-id·--before·--after 가 필요합니다")
    pid = f"prop_{_dt.datetime.now(KST).strftime('%Y%m%d%H%M%S')}_{len(store.get('proposals', [])) + 1}"
    prop = {
        "id": pid,
        "kind": args.kind,
        "topic": args.topic,
        "title": args.title,
        "body": args.body,
        "evidence": dedupe(evidence),
        "confidence": args.confidence,
        "source_agent": args.agent,
        "status": "pending",
        "at": now_iso(),
    }
    if args.record_id:
        prop["record_id"] = args.record_id
    if args.approved_by:
        prop["approved_by"] = args.approved_by
    if args.kind == "correction":
        prop["before"] = args.before
        prop["after"] = args.after
        prop["reason"] = args.reason or args.body
    if args.kind == "inference" and not args.review_after:
        prop["review_after"] = days_after(14)
    elif args.review_after:
        prop["review_after"] = args.review_after
    store.setdefault("proposals", []).append(prop)
    save_store(store)
    print(f"제안 추가 — {pid} ({args.agent}) · 대기 {summarize(store)['proposals_pending']}건")
    return 0


def _merge_one(store: dict, prop: dict) -> str:
    """제안 1건을 병합. 반환: 결과 설명."""
    if prop.get("kind") == "correction":
        if not prop.get("approved_by"):
            return "보류 — 승인자 없음"
        corr_id = apply_correction(
            store,
            prop.get("record_id", ""),
            prop.get("before", ""),
            prop.get("after", ""),
            prop.get("reason", prop.get("body", "")),
            prop.get("evidence", []),
            prop["approved_by"],
        )
        prop["status"] = "merged"
        prop["merged_at"] = now_iso()
        prop["correction_id"] = corr_id
        return f"정정 반영 {corr_id}"

    kind = prop.get("kind")
    if kind not in KINDS:
        return f"거절 — kind {kind!r}"
    base = mem_id(kind, prop.get("topic", ""))
    existing = next((r for r in store["records"] if r["id"] == base), None)
    target = existing
    if existing and existing.get("title") != prop.get("title"):
        base = unique_id(store, base)
        target = None
    new = make_record(
        kind,
        prop["topic"],
        prop["title"],
        prop["body"],
        prop.get("evidence", []),
        confidence=prop.get("confidence", 1.0),
        source_agent=prop.get("source_agent", "proposal"),
        review_after=prop.get("review_after"),
        rid=base,
    )
    if target:
        append_history({
            "at": now_iso(), "action": "merge", "record_id": target["id"],
            "rev": target.get("rev", 1), "before": target, "proposal_id": prop.get("id"),
        })
        new["rev"] = int(target.get("rev", 1)) + 1
        new["created_at"] = target.get("created_at")
        # 같은 id 는 교체한다(중복 append 금지)
        store["records"] = [new if r is target else r for r in store["records"]]
    else:
        store["records"].append(new)
    prop["status"] = "merged"
    prop["merged_at"] = now_iso()
    prop["record_id"] = new["id"]
    prop["record_rev"] = new["rev"]
    return f"{new['id']} rev {new['rev']} ({new['status']})"


def cmd_merge(args) -> int:
    store = load_store()
    pending = [p for p in store.get("proposals", []) if p.get("status") == "pending"]
    if args.only:
        pending = [p for p in pending if p.get("id") == args.only]
    if not pending:
        print("병합할 대기 제안이 없습니다")
        return 0
    results = []
    for p in pending:
        res = _merge_one(store, p)
        results.append(f"  · {p.get('id')} → {res}")
    if args.dry_run:
        # 미리보기: 파일을 건드리지 않는다
        for line in results:
            print("[dry-run]" + line)
        print("dry-run — 저장하지 않았습니다")
        return 0
    problems = validate_store(store)
    if problems:
        raise SystemExit("병합 후 검증 실패 — 저장하지 않았습니다:\n  - " + "\n  - ".join(problems))
    store["updatedAt"] = now_iso()
    store["meta"]["counts"] = summarize(store)
    save_store(store)
    print("병합 완료")
    print("\n".join(results))
    return 0


def cmd_correct(args) -> int:
    store = load_store()
    evidence = []
    for e in args.evidence or []:
        evidence += [x for x in re.split(r"\s*;;\s*", e) if x.strip()]
    cid = apply_correction(
        store, args.id, args.before, args.after, args.reason,
        evidence, args.approved_by, reflect=not args.already_reflected,
    )
    problems = validate_store(store)
    if problems:
        raise SystemExit("정정 후 검증 실패 — 저장하지 않았습니다:\n  - " + "\n  - ".join(problems))
    store["updatedAt"] = now_iso()
    store["meta"]["counts"] = summarize(store)
    save_store(store)
    print(f"정정 기록 완료 — {cid} · {args.id} rev {next(r['rev'] for r in store['records'] if r['id'] == args.id)}")
    return 0


def cmd_list(args) -> int:
    store = load_store()
    recs = store.get("records", [])
    if args.status:
        recs = [r for r in recs if r.get("status") == args.status]
    if args.kind:
        recs = [r for r in recs if r.get("kind") == args.kind]
    if args.json:
        print(json.dumps(recs, ensure_ascii=False, indent=2))
        return 0
    for r in recs:
        print(f"{r['status']:10s} {r['kind']:10s} {r['confidence']:<4} {r['id']:52s} {r['title']}")
    print(f"— {len(recs)}건")
    return 0


def cmd_validate(args) -> int:
    store = load_store()
    problems = validate_store(store, fix=args.fix)
    fixed = len(problems) if args.fix else 0
    if args.fix:
        store["updatedAt"] = now_iso()
        store["meta"]["counts"] = summarize(store)
        save_store(store)
        problems = validate_store(store)
    if problems:
        print("\n".join("  - " + p for p in problems))
        print(f"남은 문제 {len(problems)}건" + (f" (이번에 {fixed}건 고침)" if args.fix else ""))
        return 1
    print("검증 통과" + (f" — {fixed}건 고침" if fixed else ""))
    return 0


def build_context(store: dict, topic: str | None = None) -> dict:
    def ok(r):
        return r.get("status") == "active" and evidence_count(r) >= 2

    def topic_match(r):
        if not topic:
            return True
        return topic.lower() in (r.get("topic", "") + " " + r.get("title", "")).lower()

    recs = [r for r in store.get("records", []) if ok(r) and topic_match(r)]
    prefs = [r for r in recs if r.get("kind") == "preference"]
    facts = [r for r in recs if r.get("kind") == "fact"]
    weak = [r for r in recs if r.get("kind") == "inference"]
    weak.sort(key=lambda r: (-float(r.get("confidence", 0)), -evidence_count(r)))
    blocked = [r for r in store.get("records", []) if r.get("status") == "review" and topic_match(r)]
    corrections = [c for c in store.get("corrections", []) if not topic or topic.lower() in (c.get("after", "") + c.get("reason", "")).lower()]
    return {
        "version": 1,
        "generatedAt": now_iso(),
        "source": f"Supabase quiz_sync/{SYNC_KEY}",
        "storeRev": store.get("storeRev"),
        "owner": store.get("meta", {}).get("owner"),
        "rules": [
            {"id": r["id"], "title": r["title"], "body": r["body"], "evidence": r["evidence"]}
            for r in prefs
        ],
        "facts": [
            {"id": r["id"], "topic": r["topic"], "title": r["title"], "body": r["body"], "confidence": r["confidence"]}
            for r in facts
        ],
        "weaknesses": [
            {"id": r["id"], "topic": r["topic"], "title": r["title"], "body": r["body"],
             "confidence": r["confidence"], "review_after": r.get("review_after"), "evidence_count": evidence_count(r)}
            for r in weak[:12]
        ],
        "corrections": [
            {"before": c.get("before"), "after": c.get("after"), "reason": c.get("reason"),
             "approved_by": c.get("approved_by"), "at": c.get("at"), "record_id": c.get("record_id")}
            for c in corrections[-6:]
        ],
        "blocked": [
            {"id": r["id"], "title": r["title"], "reason": f"근거 {evidence_count(r)}건 · {r.get('status')}"}
            for r in blocked[:10]
        ],
    }


def render_prompt(ctx: dict) -> str:
    lines = [
        f"[소방기술사 장기기억 v1 · {ctx['generatedAt']} · storeRev {ctx['storeRev']}]",
        f"사람: {ctx['owner']} · 출처: {ctx['source']}",
        "",
        "■ 반드시 지킬 제작 규칙 (사용자 확정)",
    ]
    if not ctx["rules"]:
        lines.append("  (없음)")
    for i, r in enumerate(ctx["rules"], 1):
        lines.append(f"  {i}. {r['title']} — {r['body']}")
    lines += ["", "■ 확인된 사실 (그대로 인용 가능)"]
    if not ctx["facts"]:
        lines.append("  (없음)")
    for r in ctx["facts"]:
        lines.append(f"  · [{r['topic']}] {r['title']} — {r['body']}")
    lines += ["", "■ 현재 취약점 (실데이터 추론 · 신뢰도·유효기간 확인 후 사용)"]
    if not ctx["weaknesses"]:
        lines.append("  (없음)")
    for r in ctx["weaknesses"]:
        lines.append(f"  · ({r['confidence']}) {r['title']} — {r['body']} [근거 {r['evidence_count']}건, 유효 {r['review_after']}]")
    lines += ["", "■ 최근 정정 (있으면 최신값을 쓴다. 이전 표기를 다시 쓰지 말 것)"]
    if not ctx["corrections"]:
        lines.append("  (없음)")
    for c in ctx["corrections"]:
        lines.append(f"  · {c['before']} → {c['after']} ({c['reason']})")
    lines += ["", "■ 검토 대기 — 생성에 쓰지 말 것 (근거 부족)"]
    if not ctx["blocked"]:
        lines.append("  (없음)")
    for r in ctx["blocked"]:
        lines.append(f"  · {r['title']} — {r['reason']}")
    lines.append("")
    return "\n".join(lines)


def cmd_export_context(args) -> int:
    store = load_store()
    ctx = build_context(store, args.topic)
    if args.format == "json":
        text = json.dumps(ctx, ensure_ascii=False, indent=2)
    else:
        text = render_prompt(ctx)
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"저장: {out}")
    else:
        sys.stdout.write(text)
    return 0


# ────────────────────────────────────────────── main
def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="memory_manager.py", description="소방기술사 AI 장기기억 v1")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("seed", help="실데이터로 초기 장기기억을 만든다")
    sp.add_argument("--from-file", help="quiz_sync 백업 JSON (없으면 Supabase 실시간)")
    sp.set_defaults(func=cmd_seed)

    sp = sub.add_parser("sync-pull", help="Supabase → 로컬 정본·MD")
    sp.add_argument("--key", default=SYNC_KEY)
    sp.set_defaults(func=cmd_sync_pull)

    sp = sub.add_parser("sync-push", help="로컬 정본 → Supabase")
    sp.add_argument("--key", default=SYNC_KEY)
    sp.add_argument("--force", action="store_true", help="서버가 바뀌었어도 덮어쓴다")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(func=cmd_sync_push)

    sp = sub.add_parser("propose", help="제안 큐에 추가")
    sp.add_argument("--kind", required=True, choices=KINDS)
    sp.add_argument("--topic", required=True)
    sp.add_argument("--title", required=True)
    sp.add_argument("--body", required=True)
    sp.add_argument("--evidence", action="append", help="근거. 여러 건은 ';;' 로 구분하거나 반복")
    sp.add_argument("--confidence", type=float, default=1.0)
    sp.add_argument("--agent", default="unknown")
    sp.add_argument("--review-after")
    sp.add_argument("--record-id", help="correction 제안이 가리키는 레코드")
    sp.add_argument("--approved-by")
    sp.add_argument("--before", help="correction: 이전 값")
    sp.add_argument("--after", help="correction: 정정 값")
    sp.add_argument("--reason", help="correction: 이유 (없으면 --body)")
    sp.set_defaults(func=cmd_propose)

    sp = sub.add_parser("merge", help="대기 제안을 정본에 병합")
    sp.add_argument("--only", help="제안 id 하나만")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(func=cmd_merge)

    sp = sub.add_parser("correct", help="오류 정정 기록")
    sp.add_argument("--id", required=True)
    sp.add_argument("--before", required=True)
    sp.add_argument("--after", required=True)
    sp.add_argument("--reason", required=True)
    sp.add_argument("--evidence", action="append")
    sp.add_argument("--approved-by", required=True)
    sp.add_argument("--already-reflected", action="store_true",
                    help="레코드 본문은 이미 고쳐져 있고 이력만 남길 때")
    sp.set_defaults(func=cmd_correct)

    sp = sub.add_parser("export-context", help="생성 AI용 요약")
    sp.add_argument("--format", choices=("prompt", "json"), default="prompt")
    sp.add_argument("--topic")
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_export_context)

    sp = sub.add_parser("list", help="레코드 목록")
    sp.add_argument("--status", choices=STATUSES)
    sp.add_argument("--kind", choices=KINDS)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("validate", help="정책 검사")
    sp.add_argument("--fix", action="store_true", help="근거 부족 active 를 review 로 내린다")
    sp.set_defaults(func=cmd_validate)
    # 별칭: 예전에 쓰던 이름
    sub.add_parser("status", help="validate 와 같음")

    args = p.parse_args(argv)
    if args.cmd == "status":
        args.func = cmd_validate
        args.fix = False
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
