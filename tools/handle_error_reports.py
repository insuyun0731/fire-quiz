#!/usr/bin/env python3
"""Phase 4 — 오류 신고 처리·연쇄 정정

`quiz_sync` 의 `yooninsu1_error_reports_v1` 에 쌓인 미처리 신고를 읽어
  1) 그 문항을 다시 찾아 G1 으로 재검증하고,
  2) 관련 콘텐츠(아카이브·notes)를 검색해 중복·모순을 찾고,
  3) 사람이 승인하면 `yooninsu1_corrections_v1` 에 정정을 올리고
     `tools/memory_manager.py` 의 AI 장기기억에 correction 을 기록한다.

    python3 tools/handle_error_reports.py                 # 분석만 (아무것도 쓰지 않음)
    python3 tools/handle_error_reports.py --json          # 분석 JSON
    python3 tools/handle_error_reports.py --input data/reports/sample.json
    python3 tools/handle_error_reports.py --apply --report-id err_xxx \
        --action invalidate --reason "NFTC 501 2.3.1.1 과 불일치" \
        --approved-by "머꽁 (윤인수 전면 위임 2026-12-03)"

종료 코드 0 분석/적용 완료 · 2 적용할 수 없는 신고 · 3 도구·네트워크 오류
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tools.verify_content as vc  # noqa: E402

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://rodxhpayhngqnovhkvdu.supabase.co")
SUPABASE_KEY = os.environ.get(
    "SUPABASE_KEY", "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
)
TABLE = "quiz_sync"
KEY_REPORTS = "yooninsu1_error_reports_v1"
KEY_CORRECTIONS = "yooninsu1_corrections_v1"
REST = SUPABASE_URL + "/rest/v1/" + TABLE

OPEN_STATES = ("open", "pending", "new", "reported")
CLOSED_STATES = ("resolved", "rejected", "wontfix", "fixed", "duplicate")


class ReportError(RuntimeError):
    """처리할 수 없는 신고·입력."""


def now_iso() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")


# ── HTTP ────────────────────────────────────────────────────
def _headers() -> dict:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": "Bearer " + SUPABASE_KEY,
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }


def http_json(method: str, url: str, body=None, timeout: int = 20):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=_headers(), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as res:  # noqa: S310
        raw = res.read().decode("utf-8")
    return json.loads(raw) if raw.strip() else None


def fetch_row(key: str):
    url = f"{REST}?sync_key=eq.{urllib.parse.quote(key)}&select=payload,updated_at"
    rows = http_json("GET", url)
    if not isinstance(rows, list) or not rows:
        return None, None
    return rows[0].get("payload"), rows[0].get("updated_at")


def put_row(key: str, payload: dict) -> None:
    http_json("POST", f"{REST}?on_conflict=sync_key", [{"sync_key": key, "payload": payload}])


def list_of(payload, field: str) -> list:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict) and isinstance(payload.get(field), list):
        return [x for x in payload[field] if isinstance(x, dict)]
    return []


# ── 신고 → 문항 찾기 ────────────────────────────────────────
def _round_key(round_name: str) -> str:
    m = re.match(r"(\d{4}-\d{2}-\d{2})\s*(오전|오후|저녁)?", str(round_name or ""))
    if not m:
        return ""
    return m.group(1) + {"오전": "-am", "오후": "-pm", "저녁": "-eve"}.get(m.group(2) or "", "")


def page_norm(page: str) -> str:
    p = str(page or "").strip().lower()
    return {"quiz": "index", "fire_quiz": "index", "기술사": "pe"}.get(p, p)


def find_question(report: dict):
    """신고가 가리키는 문항을 아카이브 → 지금 페이지 순으로 찾는다."""
    page = page_norm(report.get("page"))
    rnd = str(report.get("round") or "")
    qid = str(report.get("q_num") if report.get("q_num") is not None else report.get("qid") or "")
    qid = re.sub(r"^Q", "", qid)

    if page in ("index", "pe") and rnd:
        key = _round_key(rnd)
        path = ROOT / "archives" / page / f"{key}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            for q in data.get("questions") or []:
                if str(q.get("id")) == qid:
                    return {"page": page, "round": data.get("round") or rnd, "question": q,
                            "source": f"archives/{page}/{key}.json"}
    if page in ("index", "pe"):
        parsed = vc.parse_page(page)
        if parsed:
            for q in parsed["questions"]:
                if str(q.get("id")) == qid:
                    return {"page": page, "round": parsed["round"], "question": q, "source": f"{page}.html"}

    # 회차·번호가 없거나 틀렸으면 지문 유사도로 찾는다(70% 이상).
    prompt = str(report.get("prompt") or "")
    if prompt:
        best = None
        for p in ("index", "pe"):
            for f in (ROOT / "archives" / p).glob("*.json"):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                for q in d.get("questions") or []:
                    r = vc.difflib.SequenceMatcher(None, vc.norm(prompt), vc.norm(q.get("prompt"))).ratio()
                    if r >= 0.7 and (best is None or r > best[0]):
                        best = (r, p, d.get("round"), q, str(f.relative_to(ROOT)))
        if best:
            return {"page": best[1], "round": best[2], "question": best[3], "source": best[4],
                    "matchedBy": "prompt", "similarity": round(best[0], 3)}
    return None


# ── 재검증 ──────────────────────────────────────────────────
def recheck(q: dict, page: str, rnd: str, corpus: dict, bank: list) -> dict:
    issues = []
    issues += vc.check_schema(q, 0)
    issues += vc.check_blocked(q)
    issues += vc.check_refs(q, corpus)
    issues += vc.check_calc(q)
    issues += vc.check_similarity([q], page, rnd, bank)
    errors = [i for i in issues if i["level"] == "error"]
    return {"issues": issues, "errors": len(errors),
            "status": "fail" if errors else "pass"}


def related_content(q: dict, page: str, rnd: str, bank: list, limit: int = 5) -> list:
    """같은 지문·같은 ref 로 다른 회차에 나온 문항 — 연쇄 정정 대상."""
    out = []
    prompt = q.get("prompt") or ""
    ref = str(q.get("ref") or "")
    for item in bank:
        if item.get("page") == "notes" or item.get("round") == rnd:
            continue
        other = item.get("prompt") or ""
        sim = vc.difflib.SequenceMatcher(None, vc.norm(prompt), vc.norm(other)).ratio()
        if sim >= 0.82:
            out.append({"where": f"{item.get('page')}:{item.get('round')} Q{item.get('id')}",
                        "similarity": round(sim, 3), "prompt": other[:160]})
    out.sort(key=lambda x: -x["similarity"])
    return out[:limit]


def classify(q: dict, check: dict, related: list, report: dict) -> str:
    if check["errors"]:
        return "confirmed"
    reason = str(report.get("reason") or "")
    if related and any("정답" in reason or "해설" in reason or "근거" in reason for _ in [0]):
        return "probable"
    if related:
        return "probable"
    return "needs_review"


def suggest_action(q: dict, check: dict) -> dict:
    codes = [i["code"] for i in check["issues"] if i["level"] == "error"]
    if any(c.startswith("E-TRIVIAL") for c in codes):
        return {"action": "invalidate", "why": "조문·연도 지엽 문항 — 무효 처리 후 교체"}
    if any(c == "E-DUPLICATE" for c in codes):
        return {"action": "invalidate", "why": "중복 출제 — 무효 처리"}
    if any(c.startswith("E-CALC") for c in codes):
        return {"action": "correct", "why": "계산·단위 불일치 — 정답·해설 수정 필요(사람이 after 작성)"}
    if any(c.startswith("E-") for c in codes):
        return {"action": "correct", "why": "스키마·정답 오류 — 수정 후 재검증"}
    return {"action": "review", "why": "자동으로 확정하지 못함 — 원문 대조 후 결정"}


def analyze_reports(reports: list, corpus: dict | None = None, bank: list | None = None) -> list:
    corpus = corpus if corpus is not None else vc.load_corpus()
    bank = bank if bank is not None else vc.make_bank()
    out = []
    for rep in reports:
        status = str(rep.get("status") or "open").lower()
        if status not in OPEN_STATES:
            out.append({"id": rep.get("id"), "status": status, "skip": True,
                        "why": "이미 처리된 신고"})
            continue
        found = find_question(rep)
        if not found:
            out.append({"id": rep.get("id"), "status": "needs_review", "skip": False,
                        "why": "신고가 가리키는 문항을 찾지 못했습니다",
                        "report": {"page": rep.get("page"), "round": rep.get("round"),
                                   "q_num": rep.get("q_num"), "reason": rep.get("reason")},
                        "related": [], "check": None, "suggest": {"action": "review",
                                                                  "why": "문항 수동 확인"}})
            continue
        check = recheck(found["question"], found["page"], found["round"], corpus, bank)
        related = related_content(found["question"], found["page"], found["round"], bank)
        out.append({
            "id": rep.get("id"), "skip": False,
            "status": classify(found["question"], check, related, rep),
            "reportReason": rep.get("reason"), "memo": rep.get("memo") or "",
            "found": {"page": found["page"], "round": found["round"], "source": found["source"],
                      "q_num": found["question"].get("id"), "ref": found["question"].get("ref"),
                      "prompt": str(found["question"].get("prompt") or "")[:200],
                      "matchedBy": found.get("matchedBy")},
            "check": check, "related": related,
            "suggest": suggest_action(found["question"], check),
        })
    return out


# ── 승인 후 적용 ────────────────────────────────────────────
def correction_entry(report_id: str, analysis: dict, action: str, reason: str,
                     after: str, approved_by: str, evidence: list) -> dict:
    found = analysis.get("found") or {}
    return {
        "id": "cor_" + hashlib.sha1(f"{report_id}:{now_iso()}".encode()).hexdigest()[:10],
        "page": found.get("page"),
        "round": found.get("round"),
        "q_num": found.get("q_num"),
        "qid": str(found.get("q_num")),
        "status": "invalidated" if action == "invalidate" else "corrected",
        "effective": "exclude",
        "before": found.get("prompt") or "",
        "after": after or "",
        "reason": reason,
        "evidence": [e for e in evidence if e],
        "source_report": report_id,
        "approved_by": approved_by,
        "at": now_iso(),
    }


def pick_memory_record(q: dict, store: dict):
    """ref·지문에서 장기기억 레코드 하나를 고른다."""
    ref = str(q.get("ref") or "")
    nums = [n for _, n, _ in vc.ref_parts(ref) if n]
    recs = [r for r in store.get("records", []) if r.get("status") == "active"]
    if nums:
        for n in nums:
            for r in recs:
                if f"nftc-{n}" in r.get("id", ""):
                    return r
    text = (ref + " " + str(q.get("prompt") or "")).lower()
    best = None
    for r in recs:
        score = sum(1 for w in ["제연", "스프링클러", "소화", "피난", "연소", "감지기", "수원", "배관"]
                    if w in text and w in (r.get("body", "") + r.get("title", "")))
        if score and (best is None or score > best[0]):
            best = (score, r)
    return best[1] if best else None


def apply_correction(analysis: dict, action: str, reason: str, after: str,
                     approved_by: str, evidence: list, memory_id: str | None,
                     dry_run: bool = False) -> dict:
    report_id = analysis["id"]
    if not analysis.get("found"):
        raise ReportError("신고가 가리키는 문항을 찾지 못했습니다 — 수동 확인이 필요합니다")
    if not approved_by:
        raise ReportError("--approved-by 가 필요합니다 (승인한 사람)")
    entry = correction_entry(report_id, analysis, action, reason, after, approved_by, evidence)

    # 1) 정정 행
    corr_payload, _ = fetch_row(KEY_CORRECTIONS)
    if not isinstance(corr_payload, dict):
        corr_payload = {"corrections": []}
    corrections = corr_payload.setdefault("corrections", [])
    if any(c.get("source_report") == report_id for c in corrections):
        raise ReportError(f"이미 정정이 기록된 신고입니다: {report_id}")
    corrections.append(entry)
    corr_payload["updatedAt"] = now_iso()

    # 2) 신고 상태
    reports_payload, _ = fetch_row(KEY_REPORTS)
    changed = None
    for rep in list_of(reports_payload, "reports"):
        if rep.get("id") == report_id:
            rep["status"] = "resolved"
            rep["resolution"] = action
            rep["resolved_at"] = now_iso()
            rep["resolution_reason"] = reason
            rep["correction_id"] = entry["id"]
            changed = rep
    if reports_payload is not None:
        reports_payload["updatedAt"] = now_iso()

    # 3) AI 장기기억
    memory = {"ok": False, "why": "건너뜀"}
    try:
        import tools.memory_manager as mm
        store = mm.load_store()
        rec = None
        if memory_id:
            rec = next((r for r in store["records"] if r["id"] == memory_id), None)
            if not rec:
                raise ReportError(f"장기기억 레코드가 없습니다: {memory_id}")
        else:
            rec = pick_memory_record({"ref": (analysis.get("found") or {}).get("ref"),
                                      "prompt": (analysis.get("found") or {}).get("prompt")}, store)
        if rec:
            ev = list(evidence)
            ev.append(f"report:{report_id}")
            ev.append(f"correction:{entry['id']}")
            before = entry["before"] or "정정 전 문항"
            cid = mm.apply_correction(
                store, rec["id"], before, after or "문항 무효 처리",
                reason, ev, approved_by, reflect=bool(after) and action == "correct",
            )
            problems = mm.validate_store(store)
            if problems:
                raise ReportError("장기기억 검증 실패: " + "; ".join(problems))
            store["updatedAt"] = now_iso()
            store["meta"]["counts"] = mm.summarize(store)
            if not dry_run:
                mm.save_store(store)
            memory = {"ok": True, "record": rec["id"], "correction": cid, "dryRun": dry_run}
        else:
            memory = {"ok": False, "why": "관련 장기기억 레코드를 찾지 못함 — --memory-id 로 지정"}
    except ReportError:
        raise
    except Exception as e:  # noqa: BLE001
        memory = {"ok": False, "why": f"{type(e).__name__}: {e}"}

    if not dry_run:
        put_row(KEY_CORRECTIONS, corr_payload)
        if reports_payload is not None and changed is not None:
            put_row(KEY_REPORTS, reports_payload)
    return {"correction": entry, "report": changed, "memory": memory, "dryRun": dry_run}


# ── 출력 ────────────────────────────────────────────────────
LABEL = {"confirmed": "확정", "probable": "유력", "needs_review": "확인 필요"}
ACTION = {"invalidate": "무효 처리", "correct": "정정", "review": "사람 검토"}


def print_table(rows: list) -> None:
    if not rows:
        print("미처리 신고가 없습니다.")
        return
    print(f"미처리 신고 {len(rows)}건\n")
    for a in rows:
        if a.get("skip"):
            continue
        f = a.get("found") or {}
        print(f"· {a['id']} [{LABEL.get(a['status'], a['status'])}] {f.get('page')} {f.get('round')} Q{f.get('q_num')}")
        print(f"    신고: {a.get('reportReason')}" + (f" / {a.get('memo')}" if a.get("memo") else ""))
        print(f"    문항: {str(f.get('prompt') or '')[:90]}")
        if a.get("check"):
            print(f"    재검증: 오류 {a['check']['errors']}건")
            for i in a["check"]["issues"]:
                if i["level"] == "error":
                    print(f"      ✗ {i['code']} {i['message']}")
        for r in a.get("related") or []:
            print(f"    관련: {r['where']} ({r['similarity'] * 100:.0f}%)")
        print(f"    제안: {ACTION.get(a['suggest']['action'], a['suggest']['action'])} — {a['suggest']['why']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="오류 신고 처리·연쇄 정정")
    ap.add_argument("--input", help="오프라인/테스트용: quiz_sync 행 응답 JSON 파일")
    ap.add_argument("--corrections-input", help="오프라인/테스트용: 정정 행 JSON 파일")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="분석 결과 저장 경로")
    ap.add_argument("--apply", action="store_true", help="승인된 정정을 실제로 기록")
    ap.add_argument("--report-id", help="--apply 대상 신고 id")
    ap.add_argument("--action", choices=("invalidate", "correct"), default="invalidate")
    ap.add_argument("--reason", default="", help="정정 사유")
    ap.add_argument("--after", default="", help="정정 후 내용(무효 처리면 비워도 된다)")
    ap.add_argument("--approved-by", default="", help="승인한 사람")
    ap.add_argument("--evidence", action="append", default=[], help="근거 (여러 번 가능)")
    ap.add_argument("--memory-id", help="장기기억 레코드 id (기본: ref 로 자동 탐색)")
    ap.add_argument("--dry-run", action="store_true", help="--apply 미리보기")
    args = ap.parse_args(argv)

    try:
        if args.input:
            raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
            if isinstance(raw, dict) and "rows" in raw:
                rows = raw["rows"]
                payload = next((r.get("payload") for r in rows if r.get("sync_key") == KEY_REPORTS), None)
            else:
                payload = raw.get("payload", raw) if isinstance(raw, dict) else raw
        else:
            payload, _ = fetch_row(KEY_REPORTS)
        reports = list_of(payload, "reports")
        analyses = analyze_reports(reports)

        if args.out:
            p = Path(args.out)
            if not p.is_absolute():
                p = ROOT / p
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"at": now_iso(), "count": len(analyses), "reports": analyses},
                                    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        if args.apply:
            if not args.report_id:
                raise ReportError("--apply 에는 --report-id 가 필요합니다")
            target = next((a for a in analyses if a.get("id") == args.report_id), None)
            if not target:
                raise ReportError(f"미처리 신고에서 {args.report_id} 를 찾지 못했습니다")
            if args.dry_run:
                # 미리보기: 서버를 읽지 않고 결과 모양만 보여 준다.
                entry = correction_entry(args.report_id, target, args.action, args.reason,
                                         args.after, args.approved_by, args.evidence)
                print(json.dumps({"dryRun": True, "correction": entry}, ensure_ascii=False, indent=2))
                return 0
            result = apply_correction(target, args.action, args.reason or target["suggest"]["why"],
                                      args.after, args.approved_by, args.evidence, args.memory_id)
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
                  else f"정정 기록 완료 — {result['correction']['id']} · 신고 {args.report_id} → resolved"
                       f"\n장기기억: {result['memory']}")
            return 0

        if args.json:
            print(json.dumps({"at": now_iso(), "count": len(analyses), "reports": analyses},
                             ensure_ascii=False, indent=2))
        else:
            print_table(analyses)
        return 0
    except ReportError as e:
        print(f"처리 불가: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001
        print(f"도구 오류: {type(e).__name__}: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
