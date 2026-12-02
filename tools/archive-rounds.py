#!/usr/bin/env python3
"""회차 아카이브 생성기 — fire-quiz

index.html · pe.html 의 `QUIZ_DATE` + `QUESTIONS` 를 읽어
archives/{page}/{roundKey}.json 과 archives/manifest.json 을 만든다.

  python3 tools/archive-rounds.py --all      # git 히스토리의 모든 회차 (한 번에)
  python3 tools/archive-rounds.py --current  # 지금 작업 트리의 회차 1개 (새 회차 발행 때)

새 회차를 올릴 때 순서:
  1) index.html / pe.html 의 QUIZ_DATE · QUESTIONS · TOTAL_SECONDS 를 새 회차로 교체
  2) python3 tools/archive-rounds.py --current
  3) archives/ 와 함께 커밋·푸시  (?v= 도 함께 올린다)
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("index", "pe")
SLOT_KEY = {"오전": "am", "오후": "pm", "저녁": "eve"}
SLOT_ORDER = {"오전": 1, "오후": 2, "저녁": 3}


def sh(args):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return r.stdout


def extract_block(content):
    """`QUESTIONS = [ ... ]` 의 대괄호 블록을 문자열 그대로 떼어 낸다."""
    m = re.search(r"(?:var|const|let)\s+QUESTIONS\s*=\s*\[", content)
    if not m:
        return None
    start = content.index("[", m.start())
    i, depth, quote, esc = start, 0, None, False
    while i < len(content):
        ch = content[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
        else:
            if ch in "\"'":
                quote = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return content[start:i + 1]
        i += 1
    return None


def _parse_questions(raw):
    """QUESTIONS 블록을 JSON 으로 읽는다.

    옛 회차(11-28 이전)는 JS 객체 리터럴(`{ id: 1, ... }`, 키에 따옴표 없음)이라
    문자열 밖의 `키:` 만 골라 따옴표를 붙이고, 꼬리 쉼표를 지운 뒤 JSON 으로 읽는다.
    """
    try:
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        pass
    out = []
    i, n, quote = 0, len(raw), None
    while i < n:
        ch = raw[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(raw[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            out.append('"' if ch == "'" else ch)
            i += 1
            continue
        if ch in "{,":
            out.append(ch)
            i += 1
            while i < n and raw[i] in " \t\r\n":
                out.append(raw[i])
                i += 1
            m = re.match(r"([A-Za-z_$][\w$]*)\s*:", raw[i:])
            if m:
                out.append('"%s":' % m.group(1))
                i += m.end()
            continue
        out.append(ch)
        i += 1
    text = "".join(out)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(text)


def parse_round(content):
    """html 한 장에서 (회차명, QUESTIONS, 제한시간초) 를 뽑는다."""
    if not content:
        return None
    m = re.search(r'(?:const|var|let)\s+QUIZ_DATE\s*=\s*"([^"]+)"', content)
    raw = extract_block(content)
    if not m or not raw:
        return None
    try:
        questions = _parse_questions(raw)
    except Exception as e:  # noqa: BLE001
        print(f"  ! QUESTIONS 파싱 실패: {e}", file=sys.stderr)
        return None
    sec = re.search(r"(?:var|const|let)\s+TOTAL_SECONDS\s*=\s*(\d+)", content)
    return {
        "round": m.group(1).strip(),
        "questions": questions,
        "total_seconds": int(sec.group(1)) if sec else 60 * len(questions),
    }


def round_meta(round_name):
    """회차명 → 파일 키·날짜·시간대."""
    m = re.match(r"(\d{4}-\d{2}-\d{2})\s*(오전|오후|저녁)?", str(round_name))
    if not m:
        safe = re.sub(r"[^0-9A-Za-z가-힣]+", "-", str(round_name)).strip("-")
        return {"key": safe or "round", "date": "", "slot": ""}
    date, slot = m.group(1), m.group(2) or ""
    key = date + ("-" + SLOT_KEY[slot] if slot in SLOT_KEY else "")
    return {"key": key, "date": date, "slot": slot}


def page_payload(page, parsed, commit=None):
    meta = round_meta(parsed["round"])
    return {
        "round": parsed["round"],
        "page": page,
        "key": meta["key"],
        "total_seconds": parsed["total_seconds"],
        "questions": parsed["questions"],
        "source": {
            "file": f"{page}.html",
            "commit": commit or "working-tree",
            "capturedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        },
    }


def write_page(page, payload):
    d = os.path.join(ROOT, "archives", page)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, payload["key"] + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    return path


def collect_current():
    out = {}
    for page in PAGES:
        p = os.path.join(ROOT, f"{page}.html")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            parsed = parse_round(f.read())
        if parsed:
            out[page] = parsed
    return out


def collect_history():
    """git 히스토리를 훑어 회차별 마지막 커밋을 고른다(회차가 바뀐 뒤의 수정까지 반영)."""
    found = {}   # (page, round) -> (commit, parsed)
    order = {}   # commit 순서(오래된 것부터)
    for page in PAGES:
        commits = sh(["git", "log", "--all", "--reverse", "--format=%H", "--", f"{page}.html"]).split()
        for idx, h in enumerate(commits):
            order[h] = idx
            parsed = parse_round(sh(["git", "show", f"{h}:{page}.html"]))
            if not parsed:
                continue
            found[(page, parsed["round"])] = (h, parsed)
    return found


def build_manifest(entries):
    """entries: [(page, payload)] → manifest dict (회차 최신순)."""
    rounds = {}
    for page, payload in entries:
        meta = round_meta(payload["round"])
        item = rounds.setdefault(payload["round"], {
            "round": payload["round"],
            "key": meta["key"],
            "date": meta["date"],
            "slot": meta["slot"],
            "pages": {},
        })
        item["pages"][page] = {
            "file": f"archives/{page}/{payload['key']}.json",
            "questions": len(payload["questions"]),
            "total_seconds": payload["total_seconds"],
            "commit": payload["source"]["commit"],
        }
    items = sorted(
        rounds.values(),
        key=lambda r: (r["date"], SLOT_ORDER.get(r["slot"], 0)),
        reverse=True,
    )
    return {
        "version": 1,
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "note": "회차별 문제·O/X 복습 아카이브. tools/archive-rounds.py 가 만든다.",
        "rounds": items,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="git 히스토리의 모든 회차")
    ap.add_argument("--current", action="store_true", help="지금 작업 트리의 회차만")
    args = ap.parse_args()
    if not (args.all or args.current):
        ap.print_help()
        return 1

    manifest_path = os.path.join(ROOT, "archives", "manifest.json")
    old = {"rounds": []}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            old = json.load(f)

    entries = []          # (page, payload) — 이번에 쓴 것
    refs = {}             # round -> {page: {file, questions, ...}}

    # 기존 매니페스트의 참조는 유지한다(과거 회차를 다시 만들지 않아도 목록이 남게).
    for item in old.get("rounds", []):
        refs[item["round"]] = {
            "round": item["round"], "key": item["key"], "date": item.get("date", ""),
            "slot": item.get("slot", ""), "pages": dict(item.get("pages", {})),
        }

    if args.all:
        found = collect_history()
        for (page, _round), (h, parsed) in sorted(found.items(), key=lambda kv: (kv[0][0], kv[1][0])):
            payload = page_payload(page, parsed, h[:8])
            write_page(page, payload)
            entries.append((page, payload))
    else:
        cur = collect_current()
        if not cur:
            print("현재 회차를 읽지 못했습니다.", file=sys.stderr)
            return 2
        for page, parsed in cur.items():
            payload = page_payload(page, parsed)
            write_page(page, payload)
            entries.append((page, payload))

    fresh = build_manifest(entries)
    for item in fresh["rounds"]:
        refs[item["round"]] = item
    manifest = {
        "version": 1,
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "note": "회차별 문제·O/X 복습 아카이브. tools/archive-rounds.py 가 만든다.",
        "rounds": sorted(refs.values(), key=lambda r: (r["date"], SLOT_ORDER.get(r["slot"], 0)), reverse=True),
    }
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    for page, payload in entries:
        print(f"  ✓ archives/{page}/{payload['key']}.json  ({len(payload['questions'])}문항, {payload['round']})")
    print(f"  ✓ archives/manifest.json  ({len(manifest['rounds'])}회차)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
