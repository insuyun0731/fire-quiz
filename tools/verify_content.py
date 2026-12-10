#!/usr/bin/env python3
"""Phase 4 — 학습 콘텐츠 자동검증 (G1 기계 검증 · G2 교차검증 인터페이스)

    python3 tools/verify_content.py --page all
    python3 tools/verify_content.py --page index --json --report data/verify/last.json
    python3 tools/verify_content.py --archives --round "2026-12-03 오후"
    python3 tools/verify_content.py --file some-round.json --g2 require
    python3 tools/verify_content.py --page all --gate

종료 코드
  0  통과 — 게시해도 좋다
  2  콘텐츠 실패 — 기존 회차를 유지하고 이번 회차는 보류한다 (fail-closed)
     · 실패 내용은 data/quarantine/ 에 자동 기록된다 (--no-quarantine 으로 끌 수 있다)
  3  도구·환경 오류 — 콘텐츠 판정을 하지 못했다 (일정 루틴은 계속 돌린다, fail-open)

G1 (기계 검증, 실패 시 게시 보류)
  · 스키마 — 문항 배열·id 중복·유형·보기 4개·정답 1개·빈칸 정답
  · 정답 번호 분산 — 1~4(0~3) 고른 분포
  · 지엽 문항 차단 — 조문 번호·개정 연도 자체를 정답으로 묻는 문항
  · 계산문제 — calc 메타가 있으면 수식을 파이썬으로 다시 계산(±1%·단위 일치)
  · 중복 출제 — notes.md·archives/ 와 지문 유사도

G2 (교차검증 인터페이스, --g2 require 일 때만 게시를 막는다)
  · 문항마다 원문 인용(evidence)·시행일·적용조건·예외사항을 리포트로 낸다
  · 'AI끼리 의견 일치'만으로는 통과하지 못한다.
      통과 조건 = 사람 승인(human approve)  또는
                  서로 다른 출처 2곳 이상의 원문 인용이 실제 원문과 일치
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NFT_DIR = Path(os.environ.get("FX_NFTC_DIR") or (ROOT.parent / "nftc"))
QUAR_DIR = ROOT / "data" / "quarantine"
ARCH_DIR = ROOT / "archives"
NOTES_FILES = ("notes.md", "pe-notes.md", "essay-notes.md", "radio-notes.md")

LEVELS = {"error": 0, "warn": 1, "info": 2}
CHOICE_COUNT = 4

# ── 단위 정규화 ───────────────────────────────────────────────
UNIT_MAP = {
    "㎥": "m3", "m³": "m3", "m3": "m3", "㎥/h": "m3/h", "m3/h": "m3/h",
    "ℓ": "L", "l": "L", "L": "L", "/min": "/min",
    "㎫": "MPa", "MPa": "MPa", "㎩": "Pa", "Pa": "Pa",
    "㎏": "kg", "kg": "kg", "㎧": "m/s", "m/s": "m/s", "m/sec": "m/s",
    "㎡": "m2", "m²": "m2", "m2": "m2", "㎝": "cm", "cm": "cm",
    "㎜": "mm", "mm": "mm", "℃": "C", "°C": "C", "％": "%", "%": "%",
    "N": "N", "kW": "kW", "W": "W", "V": "V", "A": "A",
}
UNIT_TOKEN = r"(?:㎥|m³|m3|ℓ|L|㎫|MPa|㎩|Pa|㎏|kg|㎧|m/s|㎡|m²|m2|㎝|cm|㎜|mm|℃|°C|％|%|N|kW|W|V|A)(?:/(?:h|min|s|sec))?"
UNIT_RE = re.compile(UNIT_TOKEN)

BLOCK_PROMPT_RE = re.compile(
    r"(조문\s*(번호|체계)|몇\s*조|제\s*몇\s*조|어느\s*조|"
    r"조\s*번호|항\s*번호|호\s*번호|"
    r"개정\s*(연도|년도|시기|연혁)|제정\s*(연도|년도)|"
    r"몇\s*년(도)?(에|부터)?\s*(신설|개정|제정)|"
    r"신설\s*(된\s*)?(연도|년도|해)|언제\s*(신설|개정|제정))"
)

CLAUSE_ANSWER_RE = re.compile(r"^\d{1,2}(?:\.\d{1,3}){2,}$")
YEAR_ANSWER_RE = re.compile(r"^(?:19|20)\d{2}(?:년|년도)?$")
ARTICLE_ANSWER_RE = re.compile(r"^제\s*\d+\s*조(?:의\s*\d+)?$")

CALC_MARK_RE = re.compile(r"(계산|구하시오|산출|얼마인가|얼마 이상인가|수리계산)")


class ToolError(RuntimeError):
    """도구·환경 오류(종료 코드 3). 콘텐츠 판정 실패(2)와 구분한다."""


# ── 공통 도우미 ───────────────────────────────────────────────
def now_iso() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")


def strip_tags(s) -> str:
    return re.sub(r"<[^>]+>", " ", str(s or ""))


def norm(s) -> str:
    """비교용 정규화 — 태그·공백·따옴표·가운뎃점 제거."""
    return re.sub(r"[\s\u00a0'\"“”‘’·ㆍ,.;:()\[\]{}<>]", "", strip_tags(s))


def jaccard3(a: str, b: str) -> float:
    def grams(s):
        s = norm(s)
        return {s[i:i + 3] for i in range(max(0, len(s) - 2))}
    ga, gb = grams(a), grams(b)
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / float(len(ga | gb))


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _archive_mod():
    return load_module(ROOT / "tools" / "archive-rounds.py", "fq_archive_rounds")


def parse_page(page: str) -> dict | None:
    path = ROOT / f"{page}.html"
    if not path.exists():
        return None
    return _archive_mod().parse_round(path.read_text(encoding="utf-8"))


def load_corpus(nft_dir: Path = NFT_DIR) -> dict:
    """{기준번호: 본문} — 실제 존재하는 work/nftc/*.txt 만."""
    out = {}
    if not nft_dir.exists():
        return out
    for p in sorted(nft_dir.glob("*.txt")):
        try:
            out[p.stem.lower()] = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return out


def ref_parts(ref: str):
    """'NFTC 501 · 거실 배출량 2.3.1.1' → [('NFTC','501','2.3.1.1')]"""
    out = []
    text = str(ref or "")
    for m in re.finditer(r"\b(NFTC|NFPC|NFSC|NFA)\s*([0-9]{2,4}[A-Za-z]?)\b", text, re.I):
        code, num = m.group(1).upper(), m.group(2).upper()
        tail = text[m.end():m.end() + 40]
        clause = re.search(r"(\d{1,2}(?:\.\d{1,3}){1,4})", tail)
        out.append((code, num.lower() if code == "NFTC" else num, clause.group(1) if clause else ""))
    # 조문만 적힌 ref (예: 'NFTC 103 2.5.10.1')
    return out


# ── G1 검사 ──────────────────────────────────────────────────
def issue(level: str, code: str, msg: str, qid=None, detail=None) -> dict:
    return {"level": level, "code": code, "qid": qid, "message": msg,
            "detail": detail or {}}


def check_schema(q: dict, idx: int) -> list:
    out = []
    qid = q.get("id", f"#{idx + 1}")
    if q.get("id") is None:
        out.append(issue("error", "E-ID", "문항 id 가 없습니다", qid))
    if not str(q.get("prompt") or "").strip():
        out.append(issue("error", "E-PROMPT", "지문(prompt)이 비어 있습니다", qid))
    qtype = q.get("type")
    if qtype not in ("choice", "blank", "ox"):
        out.append(issue("error", "E-TYPE", f"알 수 없는 유형: {qtype!r}", qid))
    if not str(q.get("explain") or "").strip():
        out.append(issue("warn", "W-EXPLAIN", "해설(explain)이 비어 있습니다", qid))
    else:
        if 'class="ex-answer"' not in str(q.get("explain")) and "정답" not in str(q.get("explain")):
            out.append(issue("warn", "W-EXPLAIN-BADGE", "해설 머리에 정답 배지(ex-answer)가 없습니다", qid))
    if qtype == "choice":
        choices = q.get("choices")
        if not isinstance(choices, list) or len(choices) != CHOICE_COUNT:
            out.append(issue("error", "E-CHOICES", f"보기는 정확히 {CHOICE_COUNT}개여야 합니다 (지금 {len(choices or [])}개)", qid))
        elif any(not str(c or "").strip() for c in choices):
            out.append(issue("error", "E-CHOICES-EMPTY", "빈 보기가 있습니다", qid))
        elif len({norm(c) for c in choices}) != len(choices):
            out.append(issue("error", "E-CHOICES-DUP", "같은 보기가 두 번 이상 있습니다", qid))
        ai = q.get("answerIndex")
        if not isinstance(ai, int) or isinstance(ai, bool) or not (0 <= ai < CHOICE_COUNT):
            out.append(issue("error", "E-ANSWER-INDEX", f"answerIndex 가 0~{CHOICE_COUNT - 1} 정수가 아닙니다: {ai!r}", qid))
        elif isinstance(choices, list) and choices and ai >= len(choices):
            out.append(issue("error", "E-ANSWER-INDEX", "answerIndex 가 보기 범위를 벗어났습니다", qid))
    elif qtype == "blank":
        answers = q.get("answers")
        if not isinstance(answers, list) or not answers or not any(str(a).strip() for a in answers):
            out.append(issue("error", "E-ANSWERS", "빈칸 문항에 정답(answers)이 없습니다", qid))
    elif qtype == "ox":
        if not isinstance(q.get("answers"), list) or not q.get("answers"):
            if q.get("answerIndex") is None and "answer" not in q:
                out.append(issue("warn", "W-OX-ANSWER", "O/X 문항의 정답 표기가 없습니다", qid))
    return out


def answer_texts(q: dict) -> list:
    if q.get("answers"):
        return [str(a) for a in q["answers"]]
    ch = q.get("choices")
    ai = q.get("answerIndex")
    if isinstance(ch, list) and isinstance(ai, int) and 0 <= ai < len(ch):
        return [str(ch[ai])]
    if q.get("answer") is not None:
        return [str(q["answer"])]
    return []


def check_blocked(q: dict) -> list:
    """조문 번호·개정 연도 자체를 정답으로 묻는 지엽 문항 차단."""
    out = []
    prompt = str(q.get("prompt") or "")
    qid = q.get("id")
    if BLOCK_PROMPT_RE.search(prompt):
        out.append(issue("error", "E-TRIVIAL-ARTICLE",
                         "조문 번호·개정 연도 자체를 묻는 문항입니다 — 개념·원리·수치로 바꾸세요",
                         qid, {"matched": BLOCK_PROMPT_RE.search(prompt).group(0)}))
    for a in answer_texts(q):
        s = a.strip()
        if CLAUSE_ANSWER_RE.match(s) or YEAR_ANSWER_RE.match(s) or ARTICLE_ANSWER_RE.match(s):
            out.append(issue("error", "E-TRIVIAL-ANSWER",
                             f"정답이 조문 번호·연도 자체입니다: {s!r} — 실전 점수가 되지 않습니다",
                             qid, {"answer": s}))
            break
    return out


def check_distribution(questions: list) -> list:
    idxs = [q.get("answerIndex") for q in questions if q.get("type") == "choice"]
    idxs = [i for i in idxs if isinstance(i, int) and 0 <= i < CHOICE_COUNT]
    n = len(idxs)
    if n < 8:
        return []
    counts = [idxs.count(i) for i in range(CHOICE_COUNT)]
    out = []
    missing = [i + 1 for i, c in enumerate(counts) if c == 0]
    if missing:
        out.append(issue("warn", "W-ANSWER-DIST",
                         f"정답 번호 {missing} 번이 한 번도 나오지 않습니다 (분포 {counts})",
                         detail={"counts": counts}))
    share = max(counts) / float(n)
    if share >= 0.55:
        out.append(issue("warn", "W-ANSWER-DIST",
                         f"정답 번호 {counts.index(max(counts)) + 1} 번이 {share * 100:.0f}% 로 몰려 있습니다 (분포 {counts})",
                         detail={"counts": counts}))
    return out


def check_refs(q: dict, corpus: dict, strict: bool = False) -> list:
    """ref/근거가 실제 work/nftc/*.txt 로 매핑되는지."""
    out = []
    ref = str(q.get("ref") or "")
    qid = q.get("id")
    parts = ref_parts(ref)
    if not parts:
        # 기준 코드가 없는 ref 는 개념 표기('제연 · 성층화')일 수 있으므로 정보로만 남긴다.
        if re.search(r"\b(NFTC|NFPC|NFSC)\b", ref, re.I):
            out.append(issue("info", "I-REF-FORMAT", f"기준 번호를 읽지 못했습니다: {ref!r}", qid))
        return out
    for code, num, clause in parts:
        if code != "NFTC":
            out.append(issue("info", "I-REF-NON-NFTC", f"{code} {num} — NFTC 원문 코퍼스에는 없습니다", qid))
            continue
        text = corpus.get(str(num).lower())
        if text is None:
            lvl = "error" if strict else "warn"
            out.append(issue(lvl, "W-REF-MISSING",
                             f"NFTC {num} 원문 파일(work/nftc/{num}.txt)이 없습니다 — 근거 확인 불가", qid,
                             {"code": code, "num": num}))
            continue
        if clause:
            flat = re.sub(r"\s+", "", text)
            if re.sub(r"\s+", "", clause) not in flat:
                out.append(issue("warn", "W-REF-CLAUSE",
                                 f"NFTC {num} 원문에서 조항 {clause} 을 찾지 못했습니다", qid,
                                 {"clause": clause}))
    return out


def _blank_unit(prompt: str) -> str:
    m = re.search(r"\(\s*\)\s*(" + UNIT_TOKEN + r")", str(prompt or ""))
    return m.group(1) if m else ""


def _unit_norm(u: str) -> str:
    u = str(u or "").strip()
    if not u:
        return ""
    if u in UNIT_MAP:
        return UNIT_MAP[u]
    m = re.match(r"([^/]+)(/.*)?$", u)
    if m:
        head, tail = m.group(1), m.group(2) or ""
        return UNIT_MAP.get(head, head) + tail
    return u


def _eval_formula(formula: str, variables: dict) -> float:
    """안전한 수식 평가 — 숫자·변수·사칙연산·거듭제곱·sqrt/abs/min/max/round 만."""
    allowed = {
        ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant, ast.Name, ast.Load,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Call,
        ast.Mod, ast.FloorDiv,
    }
    funcs = {"sqrt": math.sqrt, "abs": abs, "min": min, "max": max, "round": round,
             "log": math.log, "log10": math.log10, "exp": math.exp, "pi": math.pi}
    tree = ast.parse(str(formula), mode="eval")
    for node in ast.walk(tree):
        if type(node) not in allowed:
            raise ToolError(f"계산식에 허용되지 않은 구문: {type(node).__name__}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in funcs:
                raise ToolError("계산식에 허용되지 않은 함수")
    env = dict(funcs)
    env.update({k: float(v) for k, v in (variables or {}).items()})
    return float(eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, env))  # noqa: S307


def check_calc(q: dict) -> list:
    """calc 메타가 있으면 수식·단위·정답을 다시 계산한다 (±1%)."""
    out = []
    qid = q.get("id")
    calc = q.get("calc")
    if not isinstance(calc, dict) or not calc:
        prompt = str(q.get("prompt") or "")
        if q.get("type") == "blank" and CALC_MARK_RE.search(prompt) and re.search(r"\d", prompt) and len(prompt) > 20:
            out.append(issue("info", "I-CALC-NOMETA",
                             "계산문제로 보이지만 calc 메타(수식·변수)가 없어 재계산하지 못했습니다", qid))
        return out
    formula = calc.get("formula")
    if not formula:
        out.append(issue("error", "E-CALC-FORMULA", "calc.formula 가 없습니다", qid))
        return out
    try:
        value = _eval_formula(str(formula), calc.get("variables") or calc.get("vars") or {})
    except ToolError as e:
        out.append(issue("error", "E-CALC-EXPR", f"계산식을 평가하지 못했습니다: {e}", qid, {"formula": formula}))
        return out
    except Exception as e:  # noqa: BLE001
        out.append(issue("error", "E-CALC-EXPR", f"계산식 오류: {e}", qid, {"formula": formula}))
        return out

    expected = calc.get("answer")
    if expected is None:
        nums = [a for a in answer_texts(q) if re.match(r"^-?[\d,]+(?:\.\d+)?$", str(a).strip())]
        expected = nums[0] if nums else None
    if expected is None:
        out.append(issue("error", "E-CALC-ANSWER", "calc 정답 또는 수치 정답이 없습니다", qid))
        return out
    try:
        exp = float(str(expected).replace(",", ""))
    except ValueError:
        out.append(issue("error", "E-CALC-ANSWER", f"정답을 수치로 읽지 못했습니다: {expected!r}", qid))
        return out
    tol = max(abs(value) * 0.01, 1e-9)
    if abs(value - exp) > tol:
        out.append(issue("error", "E-CALC-MISMATCH",
                         f"계산 결과 {value:g} 와 정답 {exp:g} 가 1% 넘게 다릅니다", qid,
                         {"computed": value, "expected": exp, "formula": formula}))

    unit = calc.get("unit")
    prompt_unit = _blank_unit(q.get("prompt") or "")
    if unit and prompt_unit and _unit_norm(unit) != _unit_norm(prompt_unit):
        out.append(issue("error", "E-CALC-UNIT",
                         f"계산 단위 {unit!r} 와 지문 단위 {prompt_unit!r} 가 다릅니다", qid,
                         {"calc_unit": unit, "prompt_unit": prompt_unit}))
    elif unit:
        joined = " ".join(answer_texts(q)) + " " + str(q.get("prompt") or "")
        if _unit_norm(unit) not in {_unit_norm(u) for u in UNIT_RE.findall(joined)}:
            out.append(issue("warn", "W-CALC-UNIT",
                             f"정답·지문에 계산 단위 {unit!r} 표기가 보이지 않습니다", qid))
    return out


# ── 5차 필수 검사 (2026-12-10) ────────────────────────────────
# 교안 3색 강조 · 5줄 초과 문단 · 서술형 timePlan 합계 · 60문제 studySection 빈값
# 규칙 출처: 비공개 prompts/01 의 「게시 전 확인」 (2026-12-08 4차) · docs/PHASE5-SCHEMAS.md
P5_LINE_CHARS = 32.5     # 400px 실측(2026-12-10) — 한 줄에 들어가는 글자 수
P5_MAX_LINES = 5
P5_PARA_MAX_CHARS = 180  # 5줄 ≈ 165자 — 계산 오차를 감안한 상한(넘으면 400px 에서 5줄 초과)
P5_ESSAY_SINCE = "2026-12-09"   # deductPoints·timePlan 규격이 확정된 회차
P5_HL = ("hl-num", "hl-exc", "hl-trap")
P5_PARA_SKIP = re.compile(r"foot-note|tbl-tip|tbl-cap")


def study_rounds(html: str) -> list:
    """[(회차, 패널 HTML)] — 문서 순서(최신 회차가 먼저)."""
    starts = [m.start() for m in re.finditer(r'<section class="round-panel', html)]
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(html)
        chunk = html[s:e]
        m = re.search(r'data-round-id="([^"]+)"', chunk)
        if m:
            out.append((m.group(1), chunk))
    return out


def study_sections(panel: str) -> list:
    """[(절 번호, 절 id, 절 HTML)]"""
    parts = panel.split('<section class="ch-sec"')
    out = []
    for chunk in parts[1:]:
        body = chunk.split("</section>")[0]
        sid = re.search(r'id="([^"]+)"', chunk[:120])
        sn = re.search(r'<span class="sn">([^<]+)</span>', body)
        out.append(((sn.group(1).strip() if sn else ""), (sid.group(1) if sid else ""), body))
    return out


def p5_paragraph_chars(p: str) -> int:
    return len(re.sub(r"\s+", " ", strip_tags(p)).strip())


def check_phase5_study(html: str) -> list:
    """최신 회차 교안만 본다 — 옛 회차는 4차 이전 규격이라 검사 대상이 아니다."""
    out = []
    rounds = study_rounds(html)
    if not rounds:
        out.append(issue("error", "E-P5-STUDY", "study.html 에서 회차 패널을 읽지 못했습니다"))
        return out
    latest, panel = max(rounds, key=lambda r: r[0])
    for num, sid, body in study_sections(panel):
        counts = {k: len(re.findall(r'class="[^"]*\b' + k + r'\b', body)) for k in P5_HL}
        total = sum(counts.values())
        if not all(counts.values()):
            miss = [k for k, v in counts.items() if not v]
            out.append(issue("error", "E-P5-HL-MISSING",
                             f"{latest} {num} — 3색 강조가 빠졌습니다({', '.join(miss)})", sid, counts))
        if not (3 <= total <= 6):
            out.append(issue("error", "E-P5-HL-COUNT",
                             f"{latest} {num} — 한 절 강조 {total}개 (3~6개여야 합니다)", sid, counts))
        for m in re.finditer(r'<p(\s[^>]*)?>(.*?)</p>', body, re.S):
            cls = m.group(1) or ""
            inner = m.group(2)
            if P5_PARA_SKIP.search(cls) or re.search(r'<(br|table|figure|svg|ul|ol|div)\b', inner, re.I):
                continue
            chars = p5_paragraph_chars(inner)
            lines = chars / P5_LINE_CHARS
            if chars > P5_PARA_MAX_CHARS:
                head = re.sub(r"\s+", " ", strip_tags(inner)).strip()[:26]
                out.append(issue("error", "E-P5-PARA",
                                 f"{latest} {num} — 5줄 초과 문단(약 {lines:.1f}줄·{chars}자): {head}…", sid))
    return out


def essay_rounds(html: str) -> list:
    i = html.find("const ROUNDS")
    if i < 0:
        return []
    j = html.find("const MARKS_KEY", i)
    blob = html[html.find("[", i):html.rfind("]", i, j if j > 0 else len(html)) + 1]
    try:
        data = json.loads(blob)
    except Exception:  # noqa: BLE001
        return []
    return data if isinstance(data, list) else []


def _minutes_of(time_text: str):
    m = re.search(r"(\d+)\s*분", str(time_text or ""))
    return int(m.group(1)) if m else None


def check_phase5_essay(html: str) -> list:
    out = []
    rounds = essay_rounds(html)
    if not rounds:
        out.append(issue("error", "E-P5-ESSAY", "essay.html 에서 ROUNDS 를 읽지 못했습니다"))
        return out
    latest = max(str(r.get("id") or "")[:10] for r in rounds)
    old_rounds, old_items = 0, 0
    for r in rounds:
        rid = str(r.get("id") or "")
        if rid[:10] < P5_ESSAY_SINCE:
            old_rounds += 1
            old_items += len(r.get("items") or [])
            continue
        lvl = "error"
        for item in r.get("items") or []:
            if (item.get("kind") or "essay") != "essay":
                continue
            dp = item.get("deductPoints")
            if not (isinstance(dp, list) and len(dp) == 3 and all(str(x).strip() for x in dp)):
                out.append(issue(lvl, "E-P5-ESSAY-DP", f"{rid} 서술형 — deductPoints(감점 3선)가 없거나 3개가 아닙니다", item.get("id")))
            tp = item.get("timePlan")
            if not (isinstance(tp, list) and len(tp) >= 2):
                out.append(issue(lvl, "E-P5-ESSAY-TP", f"{rid} 서술형 — timePlan(소문항 권장시간)이 없습니다", item.get("id")))
                continue
            pts = sum(int(x.get("points") or 0) for x in tp if isinstance(x, dict))
            mins = sum(int(x.get("minutes") or 0) for x in tp if isinstance(x, dict))
            want_pts = int(item.get("points") or 0)
            want_min = _minutes_of(item.get("time"))
            if want_pts and pts != want_pts:
                out.append(issue(lvl, "E-P5-ESSAY-TP-PTS",
                                 f"{rid} 서술형 — timePlan 배점 합 {pts}점 ≠ 문항 {want_pts}점", item.get("id")))
            if want_min and mins != want_min:
                out.append(issue(lvl, "E-P5-ESSAY-TP-MIN",
                                 f"{rid} 서술형 — timePlan 시간 합 {mins}분 ≠ 제한시간 {want_min}분", item.get("id")))
            if any(not isinstance(x, dict) or not str(x.get("label") or "").strip() for x in tp):
                out.append(issue(lvl, "E-P5-ESSAY-TP-LABEL", f"{rid} 서술형 — timePlan 구간 이름이 비었습니다", item.get("id")))
    if old_rounds:
        out.append(issue("info", "I-P5-ESSAY-OLD",
                         f"{P5_ESSAY_SINCE} 이전 회차 {old_rounds}개(문항 {old_items}개)는 5차 규격 이전이라 검사에서 뺐습니다"))
    return out


def check_phase5_quiz(rounds: list) -> list:
    """60문제 문항의 studySection 빈값 — 오답에서 교안 절로 1탭에 가는 연결고리."""
    out = []
    for page, rnd, questions, src in rounds:
        empty, no_clause = [], []
        for q in questions:
            if not isinstance(q, dict):
                continue
            if not str(q.get("studySection") or "").strip():
                empty.append(q.get("id"))
            if not (isinstance(q.get("clauseRef"), list) and q.get("clauseRef")):
                no_clause.append(q.get("id"))
        if empty:
            out.append(issue("error", "E-P5-STUDY-SEC",
                             f"{page} {rnd} — studySection 이 빈 문항 {len(empty)}개: {empty[:8]}",
                             detail={"ids": empty}))
        if no_clause:
            out.append(issue("info", "I-P5-CLAUSEREF",
                             f"{page} {rnd} — clauseRef 가 없는 문항 {len(no_clause)}개(해설에서 자동 추출)",
                             detail={"ids": no_clause[:8]}))
    return out


def verify_phase5_content(study_html: str, essay_html: str, rounds: list) -> dict:
    issues = check_phase5_study(study_html) + check_phase5_essay(essay_html) + check_phase5_quiz(rounds)
    errors = [i for i in issues if i["level"] == "error"]
    warns = [i for i in issues if i["level"] == "warn"]
    return {"status": "fail" if errors else "pass", "errors": len(errors), "warnings": len(warns), "issues": issues}


def make_bank() -> list:
    """중복 출제 비교용 기존 지문 — archives 전체 + notes 요약."""
    bank = []
    if ARCH_DIR.exists():
        for p in sorted(ARCH_DIR.glob("*/*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            for q in d.get("questions") or []:
                bank.append({"src": f"{d.get('page')}:{d.get('round')}", "page": d.get("page"),
                             "round": d.get("round"), "id": q.get("id"), "prompt": q.get("prompt", "")})
    for name in NOTES_FILES:
        p = ROOT / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for para in re.split(r"\n\s*\n", text):
            para = re.sub(r"^#+\s*", "", para.strip())
            para = re.sub(r"^[-*]\s*", "", para)
            if 30 <= len(para) <= 500:
                bank.append({"src": name, "page": "notes", "round": "", "id": None, "prompt": para})
    return bank


def check_similarity(questions: list, page: str, rnd: str, bank: list,
                     err_at: float = 0.95, warn_at: float = 0.86) -> list:
    out = []
    for q in questions:
        prompt = str(q.get("prompt") or "")
        if len(norm(prompt)) < 25:
            continue
        # '복습 · …', '(재출제)' 로 표시한 문항은 다시 묻는 것이 학습법이다 — 중복으로 막지 않는다.
        intentional = bool(re.search(r"복습|재출제|오답", str(q.get("ref") or "")))
        best = None
        for item in bank:
            if item.get("page") == page and item.get("round") == rnd:
                continue  # 같은 회차(자기 자신·같은 회차 아카이브)는 제외
            # 화안기와 기술사는 다른 시험이라 서로 다른 지문을 써도 된다. 같은 페이지 안에서만 중복을 본다.
            if item.get("page") not in (page, "notes"):
                continue
            other = item.get("prompt") or ""
            if abs(len(other) - len(prompt)) > max(len(prompt), len(other)) * 0.6:
                continue
            if jaccard3(prompt, other) < 0.5:
                continue
            ratio = difflib.SequenceMatcher(None, norm(prompt), norm(other)).ratio()
            if best is None or ratio > best[0]:
                best = (ratio, item)
        if not best:
            continue
        ratio, item = best
        where = f"{item['src']} Q{item.get('id')}" if item.get("id") is not None else item["src"]
        if intentional:
            if ratio >= warn_at:
                out.append(issue("info", "I-REASK",
                                 f"복습 재출제 — 기존 지문과 {ratio * 100:.0f}% 같습니다({where})",
                                 q.get("id"), {"similarity": round(ratio, 3), "source": item["src"]}))
            continue
        if ratio >= err_at:
            out.append(issue("error", "E-DUPLICATE",
                             f"기존 지문과 {ratio * 100:.0f}% 같습니다 — 중복 출제({where})",
                             q.get("id"), {"similarity": round(ratio, 3), "source": item["src"]}))
        elif ratio >= warn_at:
            out.append(issue("warn", "W-SIMILAR",
                             f"기존 지문과 {ratio * 100:.0f}% 비슷합니다 — 중복 출제({where})",
                             q.get("id"), {"similarity": round(ratio, 3), "source": item["src"]}))
    return out


# ── G2 교차검증 ──────────────────────────────────────────────
def _evidence_file(src: str, corpus: dict):
    m = re.search(r"NFTC\s*([0-9]{2,4}[A-Za-z]?)", str(src or ""), re.I)
    if not m:
        return None
    return corpus.get(m.group(1).lower())


def check_g2(q: dict, corpus: dict) -> dict:
    """문항 하나의 교차검증 상태. AI 의견 일치만으로는 통과하지 못한다."""
    qid = q.get("id")
    review = q.get("review") if isinstance(q.get("review"), dict) else {}
    evidence = review.get("evidence") if isinstance(review.get("evidence"), list) else []
    checks = review.get("checks") if isinstance(review.get("checks"), list) else []

    rows = []
    verbatim_sources = set()
    for ev in evidence:
        if not isinstance(ev, dict):
            continue
        quote = str(ev.get("quote") or "")
        src = str(ev.get("source") or ev.get("ref") or "")
        text = _evidence_file(src, corpus)
        verbatim = False
        if text is not None and len(norm(quote)) >= 15:
            verbatim = norm(quote) in norm(text)
        eff = str(ev.get("effective") or "")
        try:
            eff_ok = bool(eff) and bool(dt.date.fromisoformat(re.sub(r"[^\d-]", "-", eff)[:10]))
        except ValueError:
            eff_ok = bool(re.search(r"(19|20)\d{2}\s*[.\-년]\s*\d{1,2}", eff))
        conditions = ev.get("conditions")
        exceptions = ev.get("exceptions")
        rows.append({
            "source": src, "quote_len": len(norm(quote)), "verbatim": verbatim,
            "effective": eff, "effective_ok": eff_ok,
            "conditions": conditions if isinstance(conditions, list) else [],
            "exceptions": exceptions if isinstance(exceptions, list) else [],
            "has_conditions_field": isinstance(conditions, list),
            "has_exceptions_field": isinstance(exceptions, list),
        })
        if verbatim:
            verbatim_sources.add(re.sub(r"\s+", " ", src).strip())

    human = [c for c in checks if isinstance(c, dict)
             and str(c.get("role", "")).lower() in ("human", "사람", "editor")
             and str(c.get("verdict", "")).lower() in ("approve", "approved", "승인", "ok", "agree")]
    ai = [c for c in checks if isinstance(c, dict)
          and str(c.get("role", "")).lower() in ("ai", "model", "agent")
          and str(c.get("verdict", "")).lower() in ("agree", "ok", "pass")]
    ai_only = bool(ai) and not human and len(verbatim_sources) < 2

    reasons = []
    if not evidence:
        reasons.append("원문 인용(evidence) 없음")
    if evidence and not any(r["verbatim"] for r in rows):
        reasons.append("원문과 일치하는 인용 없음")
    if evidence and not all(r["effective_ok"] for r in rows):
        reasons.append("시행일 표기 없음/형식 오류")
    if evidence and not all(r["has_conditions_field"] and r["has_exceptions_field"] for r in rows):
        reasons.append("적용조건·예외사항 칸 없음")
    if ai_only:
        reasons.append("AI 의견 일치만으로는 통과 불가(사람 승인 또는 서로 다른 출처 2곳 필요)")

    if evidence and not human and len(verbatim_sources) < 2:
        reasons.append("사람 승인 또는 서로 다른 출처 2곳의 원문 일치가 필요")
    passed = (not reasons) and (bool(human) or len(verbatim_sources) >= 2)
    if not evidence and human:
        reasons.append("사람 승인만으로는 부족 — 원문 인용이 필요")
        passed = False

    return {
        "qid": qid, "evidence_count": len(evidence), "rows": rows,
        "human_approved": bool(human), "ai_checks": len(ai),
        "ai_only": ai_only, "passed": passed, "reasons": reasons, "status": "pass" if passed else "review",
    }


# ── 회차 검증 ────────────────────────────────────────────────
def verify_round(page: str, rnd: str, questions: list, corpus: dict, bank: list,
                 g2_mode: str = "advisory", strict_ref: bool = False) -> dict:
    if not isinstance(questions, list):
        raise ToolError("questions 가 배열이 아닙니다")
    ids = [str(q.get("id")) for q in questions if isinstance(q, dict)]
    dup_ids = sorted({i for i in ids if ids.count(i) > 1})
    issues = []
    if not questions:
        issues.append(issue("error", "E-EMPTY", "문항이 하나도 없습니다"))
    if dup_ids:
        issues.append(issue("error", "E-ID-DUP", f"문항 id 가 중복됩니다: {dup_ids}", detail={"ids": dup_ids}))
    for i, q in enumerate(questions):
        if not isinstance(q, dict):
            issues.append(issue("error", "E-ITEM", f"{i + 1}번째 항목이 객체가 아닙니다"))
            continue
        issues += check_schema(q, i)
        issues += check_blocked(q)
        issues += check_refs(q, corpus, strict_ref)
        issues += check_calc(q)
    issues += check_distribution(questions)
    issues += check_similarity(questions, page, rnd, bank)

    g2 = [check_g2(q, corpus) for q in questions if isinstance(q, dict)]
    g2_review = [r for r in g2 if not r["passed"]]
    errors = [i for i in issues if i["level"] == "error"]
    warns = [i for i in issues if i["level"] == "warn"]
    hold = bool(errors) or (g2_mode == "require" and bool(g2_review))
    return {
        "page": page, "round": rnd, "questions": len(questions),
        "g1": {"status": "fail" if errors else "pass", "errors": len(errors), "warnings": len(warns), "issues": issues},
        "g2": {"mode": g2_mode, "status": "fail" if g2_review else "pass",
               "blocking": bool(g2_review) and g2_mode == "require",
               "coverage": f"{len(g2) - len(g2_review)}/{len(g2)}", "rows": g2},
        "decision": "hold" if hold else "publish",
    }


def load_rounds(args) -> list:
    """[(page, round, questions, source_path)]"""
    rounds = []
    if args.file:
        for f in args.file:
            p = Path(f)
            if not p.is_absolute():
                p = ROOT / p
            if not p.exists():
                raise ToolError(f"파일이 없습니다: {f}")
            if p.suffix.lower() in (".html", ".htm"):
                parsed = _archive_mod().parse_round(p.read_text(encoding="utf-8"))
                if not parsed:
                    raise ToolError(f"QUESTIONS 블록을 읽지 못했습니다: {f}")
                page = p.stem
                rounds.append((page, parsed["round"], parsed["questions"], str(p)))
            else:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    rounds.append((p.stem, args.round or "", data, str(p)))
                else:
                    rounds.append((data.get("page") or p.stem, data.get("round") or args.round or "",
                                   data.get("questions") or [], str(p)))
        return rounds

    if args.archives:
        if not ARCH_DIR.exists():
            raise ToolError("archives/ 가 없습니다")
        for p in sorted(ARCH_DIR.glob("*/*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            if args.round and data.get("round") != args.round:
                continue
            rounds.append((data.get("page") or p.parent.name, data.get("round") or "",
                           data.get("questions") or [], str(p)))
        return rounds

    pages = ["index", "pe"] if args.page in ("all", None) else [args.page]
    for page in pages:
        if page not in ("index", "pe"):
            raise ToolError(f"지원하지 않는 페이지: {page}")
        parsed = parse_page(page)
        if not parsed:
            raise ToolError(f"{page}.html 에서 QUESTIONS 를 읽지 못했습니다")
        if args.round and parsed["round"] != args.round:
            continue
        rounds.append((page, parsed["round"], parsed["questions"], str(ROOT / f"{page}.html")))
    return rounds


def quarantine(rounds: list, report: dict) -> list:
    QUAR_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    written = []
    for r in rounds:
        if r["decision"] != "hold":
            continue
        name = f"{stamp}-{r['page']}-{re.sub(r'[^0-9A-Za-z가-힣]+', '-', r['round']) or 'round'}.json"
        path = QUAR_DIR / name
        path.write_text(json.dumps({
            "at": now_iso(), "reason": "content-verification-failed",
            "page": r["page"], "round": r["round"],
            "source": r.get("source"), "decisions": r,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            written.append(str(path.relative_to(ROOT)))
        except ValueError:
            written.append(str(path))
    index_path = QUAR_DIR / "index.jsonl"
    with index_path.open("a", encoding="utf-8") as f:
        for path in written:
            f.write(json.dumps({"at": now_iso(), "file": path, "reason": "content-verification-failed"},
                               ensure_ascii=False) + "\n")
    return written


def print_text(report: dict) -> None:
    p5 = report.get("phase5")
    if p5:
        print(f"\n[5차 필수 검사] {p5['status']} · 오류 {p5['errors']} · 정보 {len(p5['issues']) - p5['errors']}")
        for i in p5["issues"]:
            mark = {"error": "✗", "warn": "⚠", "info": "·"}[i["level"]]
            print(f"  {mark} {i['code']} {i['message']}")
    for r in report["rounds"]:
        print(f"\n[{r['page']}] {r['round']} · {r['questions']}문항")
        for i in r["g1"]["issues"]:
            mark = {"error": "✗", "warn": "⚠", "info": "·"}[i["level"]]
            print(f"  {mark} {i['code']} Q{i.get('qid')} — {i['message']}")
        if r["g2"]["mode"] != "off":
            tail = "" if r["g2"]["status"] == "pass" else " — 원문 인용·시행일·조건·예외를 채우세요"
            if r["g2"]["status"] != "pass" and not r["g2"]["blocking"]:
                tail = " — 권고(advisory): 게시는 막지 않습니다"
            print(f"  G2 {r['g2']['status']} · 커버리지 {r['g2']['coverage']}" + tail)
        print(f"  → {'게시 보류(HOLD)' if r['decision'] == 'hold' else '게시 가능(PUBLISH)'}")
    print(f"\n결정: {report['decision'].upper()} (exit {report['exit']})")
    if report.get("quarantine"):
        print("보류 큐: " + ", ".join(report["quarantine"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Phase 4 학습 콘텐츠 자동검증 (G1·G2)")
    ap.add_argument("--page", choices=("index", "pe", "all"), default="all")
    ap.add_argument("--file", action="append", help="HTML 페이지 또는 회차 JSON (여러 번 가능)")
    ap.add_argument("--archives", action="store_true", help="archives/ 전체 회차")
    ap.add_argument("--round", help="이 회차 이름만 검사")
    ap.add_argument("--g2", choices=("off", "advisory", "require"), default="advisory")
    ap.add_argument("--gate", action="store_true", help="--g2 require 와 같다")
    ap.add_argument("--strict-ref", action="store_true", help="원문 파일이 없는 ref 도 실패로 본다")
    ap.add_argument("--json", action="store_true", help="JSON 만 출력")
    ap.add_argument("--report", help="리포트 JSON 저장 경로")
    ap.add_argument("--no-quarantine", action="store_true", help="보류 큐에 쓰지 않는다")
    ap.add_argument("--nftc-dir", help="원문 디렉터리 (기본 ../nftc)")
    args = ap.parse_args(argv)
    if args.gate:
        args.g2 = "require"

    try:
        corpus = load_corpus(Path(args.nftc_dir) if args.nftc_dir else NFT_DIR)
        bank = make_bank()
        raw_rounds = load_rounds(args)
        if not raw_rounds:
            raise ToolError("검사할 회차가 없습니다")
        rounds = []
        for page, rnd, questions, src in raw_rounds:
            r = verify_round(page, rnd, questions, corpus, bank, args.g2, args.strict_ref)
            r["source"] = src
            rounds.append(r)
        # 5차 필수 검사 — 교안·서술형·60문제 메타(2026-12-10)
        study_html = (ROOT / "study.html").read_text(encoding="utf-8") if (ROOT / "study.html").exists() else ""
        essay_html = (ROOT / "essay.html").read_text(encoding="utf-8") if (ROOT / "essay.html").exists() else ""
        p5 = verify_phase5_content(study_html, essay_html, raw_rounds)
        hold_p5 = p5["status"] == "fail"
        decision = "hold" if (any(r["decision"] == "hold" for r in rounds) or hold_p5) else "publish"
        report = {
            "version": 2, "generatedAt": now_iso(), "tool": "verify_content.py",
            "nftcDir": str(Path(args.nftc_dir) if args.nftc_dir else NFT_DIR),
            "corpusFiles": len(corpus), "decision": decision,
            "exit": 2 if decision == "hold" else 0,
            "phase5": p5,
            "rounds": rounds,
        }
        if decision == "hold" and not args.no_quarantine:
            report["quarantine"] = quarantine(rounds, report)
        if args.report:
            p = Path(args.report)
            if not p.is_absolute():
                p = ROOT / p
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            if not corpus:
                print(f"! 원문 코퍼스가 비어 있습니다: {report['nftcDir']}", file=sys.stderr)
            print_text(report)
        return report["exit"]
    except ToolError as e:
        print(f"도구 오류: {e}", file=sys.stderr)
        if args.json:
            print(json.dumps({"version": 1, "error": str(e), "exit": 3}, ensure_ascii=False))
        return 3
    except Exception as e:  # noqa: BLE001
        print(f"예상치 못한 오류: {type(e).__name__}: {e}", file=sys.stderr)
        if args.json:
            print(json.dumps({"version": 1, "error": f"{type(e).__name__}: {e}", "exit": 3}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    sys.exit(main())
