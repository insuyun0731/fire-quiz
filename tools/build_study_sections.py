#!/usr/bin/env python3
"""study.html 의 절(章節)을 뽑아 data/study-sections.json 을 만든다.

    python3 tools/build_study_sections.py            # 전체
    python3 tools/build_study_sections.py --check     # 쓰지 않고 통계만

용도
  · 문제 해설의 [📚 오늘의 공부 해당 절 보기] 버튼이 여는 모달의 본문.
  · fx.js 는 이 파일의 sections[] 만 읽어 (절 번호·제목·키워드·핵심 HTML) 을 얻는다.
  · 교안(study.html)이 새로 게시되면 이 스크립트를 다시 돌려 절 색인을 갱신한다.

추출 규칙 (2026-12-08 3차 — 엉뚱한 절이 붙던 문제 수정)
  · <section class="round-panel" data-round-id="YYYY-MM-DD"> 안의 <section class="ch-sec" id="sNNN"> 하나 = 절 1개.
  · 각 절에서 h2 의 <span class="sn">11.4</span> 를 절 번호로 쓴다.
  · 키워드는 '그 절만 가리키는 말'만 남긴다.
      - 범용 불용어(화재·설비·설치·기준·안전·방출·소화·가스·농도·압력 …)는 절을 구분하지 못하므로 버린다.
      - 문서빈도(df) 필터: 여러 절에 두루 나오는 말(≤ KW_DF 절)은 그 절의 열쇠말이 아니다.
      - 제목 핵심어(head) · 기준 코드(NFTC/NFPC) · 그 절에서만 되풀이되는 전문용어로 나눠 싣는다.
        fx.js 는 head/codes 를 '반드시 하나 걸려야 하는' 조건으로, keywords 를 점수로 쓴다.
  · 회차(round)마다 label(회차 제목) 과 topic(회차 고유 주제어 — 다른 회차와 겹치지 않는 말)을 싣는다.
    fx.js 는 문제가 그 회차 주제와 다른 분야면(위험물 지정수량·감전 등) 아예 매칭하지 않는다.
  · 모달 본문은 '핵심'만 담는다 — 문단 최대 3개(각 900자), 표 최대 2개, 그림(svg) 최대 1개.
    절 전체를 그대로 넣으면 파일이 수 MB 가 되어 폰에서 느려진다.
"""
from __future__ import annotations

import html
import json
import re
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "study.html"
DST = ROOT / "data" / "study-sections.json"
# 홈·오답노트가 읽는 가벼운 목록(회차·단원 이름만) — 같은 실행에서 함께 만든다
DAYS = ROOT / "data" / "study-days.json"

# 키워드 선별 문턱
KW_DF = 12         # 이 말이 들어 있는 절이 이 수를 넘으면 '그 절만의 말'이 아니다
HEAD_DF = 10       # 제목 낱말은 조금 더 너그럽게 (제목에 있으면 그 절의 얼굴이다)
BOLD_DF = 8        # 굵게 강조한 말(그 절이 짚는 열쇠말)의 문턱
BODY_MIN_FREQ = 2  # 본문에서 이만큼 되풀이된 말만
MAX_KW = 30

ROUND_RE = re.compile(
    r'<section class="round-panel"[^>]*data-round-id="([0-9]{4}-[0-9]{2}-[0-9]{2})"[^>]*>'
)
SEC_RE = re.compile(r'<section class="ch-sec" id="(s[0-9]+)">(.*?)</section>', re.S)
H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
SN_RE = re.compile(r'<span class="sn">([0-9]+(?:\.[0-9]+)*)</span>')
TAG_RE = re.compile(r"<[^>]+>")

# 조사·서술어·접속어 — 절을 가리키지 못하는 말
STOP = {
    "왜", "것", "이", "그", "수", "때", "더", "또", "및", "등", "위", "안", "속", "각", "한",
    "하는", "되는", "있다", "없다", "이다", "그리고", "그러나", "다만", "즉", "이때", "경우",
    "대한", "대해", "의한", "해서", "에서", "으로", "로는", "보다", "만큼", "같은", "다른",
    "이상", "미만", "이하", "한다", "된다", "아니라", "있는가", "때문", "따라서", "여기",
    "그것", "우리", "대상", "결과", "부분", "기준", "사용", "설치", "하나", "둘", "셋",
    "그래서", "함께", "있는", "가지", "자리", "설비", "사람", "시간", "확인", "검토", "유지",
    # ── 2026-12-08 추가: 어느 절에나 나오는 범용어 ──
    "화재", "방출", "소화", "가스", "물", "공기", "농도", "압력", "온도", "수량", "저장",
    "취급", "위험", "규정", "법령", "안전", "장치", "방식", "방법", "구조", "원리", "문제",
    "계산", "설계", "검토", "항목", "점검", "성능", "관리", "실제", "적용", "필요", "가능",
    "정도", "내용", "다음", "먼저", "번째", "무엇", "어디", "어떤", "누가", "여러", "상태",
    "조건", "작동", "기준개수", "단위", "숫자", "예시", "질문", "답", "본문", "교재", "사이",
    "그림", "표에", "때까지", "이내", "초과", "미달", "최소", "최대", "기본", "일반", "특수",
    "위해", "통해", "따라", "대하", "관하", "의하", "위한", "이는", "여부", "각각", "모두",
    "아니", "없이", "있게", "되게", "만들", "만든", "놓기", "쓰는", "하는", "되는", "있는",
    "없는", "같이", "처럼", "부터", "까지", "에서", "에게", "에는", "에도", "으로", "로서",
    "로써", "이나", "거나", "지만", "면서", "므로", "하려", "해야", "한다", "된다", "이다",
    "원칙", "높음", "수준", "실무", "주의", "분류", "합계", "공식", "형식", "오류", "정리",
    "봐야", "알아", "아는", "났을", "후의", "전에", "밖에", "뒤에", "위에", "아래", "되면",
    "하면", "하면", "라면", "다면", "인가", "무엇인가", "얼마", "어느", "그때", "이런", "저런",
    "저장량", "가산량", "가산", "규칙", "계산하", "추정임", "밝히고", "형성", "생성물", "흡수",
    "분해", "자릿수", "절반", "보조", "전체", "일부", "단순", "중요", "핵심", "우선", "다시",
    # 물리·화학 과정을 두루 가리키는 말 — 어느 절에나 나온다
    "증발", "응축", "가열", "냉각", "팽창", "수축", "흡열", "발열", "반응", "생성", "연소",
    "폭발", "열전달", "전도", "대류", "복사", "입자", "분자", "원자", "액체", "고체", "기체",
}

# 서술어 어미(…한다·…된다·…있다·…없다·…이다)로 끝나는 토큰은 열쇠말이 아니다
VERB_END = ("한다", "된다", "있다", "없다", "이다", "인다", "린다", "긴다", "난다",
            "보인", "같은", "라는", "이라는", "라고", "하고", "되고", "되어", "하여", "하지")

# 제목에 있어도 절을 구분하지 못하는 넓은 말 — 머리말 낱말(head)에서 뺀다
HEAD_STOP = {
    "소방", "건축", "체계", "물리", "화학", "개선", "상충", "해소", "공학", "수리", "갈래",
    "목록", "이름", "크기", "측정", "변화", "판정", "내용", "상태", "공간", "구조", "원리",
    "문제", "방법", "대상", "기준", "성능", "관리", "설계", "검토", "점검", "항목", "비교",
}

# 명사가 아닌 꼬리 — '비우고'·'식의'·'무슨'·'두지' 같은 제목 조각을 걸러 낸다
BAD_TAIL = ("다", "고", "며", "서", "게", "지", "나", "면", "야", "라", "인", "의", "과", "와",
            "을", "를", "는", "은", "이", "가", "도", "만", "로", "려", "켜", "쳐", "해", "하",
            "되", "니", "까", "럼", "써", "죠", "요", "네")

PARTICLES = (
    "에서는", "에게서", "으로는", "에서", "으로", "까지", "부터", "보다", "처럼", "라고",
    "에는", "에도", "이나", "거나", "은", "는", "이", "가", "을", "를", "의", "에", "와",
    "과", "도", "로", "만", "랑", "인", "할", "한", "될", "된", "며", "서",
)


def text_of(fragment: str) -> str:
    s = TAG_RE.sub(" ", fragment)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def strip_particle(t: str) -> str:
    for p in PARTICLES:
        if len(t) >= len(p) + 1 and t.endswith(p):
            return t[: -len(p)]
    return t


def tokens(s: str) -> list[str]:
    out = []
    for raw in re.split(r"[^0-9A-Za-z가-힣]+", s):
        t = raw.strip()
        if len(t) < 2:
            continue
        t = strip_particle(t)
        if len(t) < 2 or t in STOP:
            continue
        if re.fullmatch(r"[0-9]+", t):
            continue
        if t.endswith(VERB_END) or t.endswith("다"):
            continue
        if t.endswith(BAD_TAIL):
            continue
        out.append(t)
    return out


BOLD_RE = re.compile(r"<(?:b|strong)[^>]*>(.*?)</(?:b|strong)>", re.S)


def bold_terms(body: str) -> list[str]:
    """교안이 굵게 짚은 말 — 그 절의 열쇠말이다('방출지연스위치'·'전자개방밸브' …)."""
    out: list[str] = []
    for m in BOLD_RE.finditer(body):
        t = text_of(m.group(1))
        if not (2 <= len(t) <= 24):
            continue
        if len(t) > 12 and not re.search(r"(장치|설비|밸브|스위치|배관|방식|기준|압력|농도|비|량)$", t):
            continue  # 긴 문장형 강조는 열쇠말이 아니다
        for tok in tokens(t):
            if tok not in out:
                out.append(tok)
    return out


def pick_blocks(body: str, max_p=3, max_tbl=2, max_fig=1, p_chars=900) -> list[str]:
    """본문에서 모달에 보여 줄 핵심 블록만 고른다 (문서 순서 유지)."""
    parts: list[str] = []
    p_count = tbl_count = fig_count = 0

    pattern = re.compile(
        r'(<div class="tbl-cap">.*?</div>\s*<div class="tbl-scroll">.*?</div>)'
        r"|(<figure class=\"fig\">.*?</figure>)"
        r"|(<p>.*?</p>)",
        re.S,
    )
    for m in pattern.finditer(body):
        block = m.group(1) or m.group(2) or m.group(3)
        if not block:
            continue
        if block.startswith('<div class="tbl-cap"'):
            if tbl_count >= max_tbl:
                continue
            tbl_count += 1
            parts.append(block)
        elif block.startswith("<figure"):
            if fig_count >= max_fig:
                continue
            if len(block) > 6000:
                cap = re.search(r"<figcaption>(.*?)</figcaption>", block, re.S)
                if cap:
                    parts.append("<figure class=\"fig fig--cap\"><figcaption>%s</figcaption></figure>" % cap.group(1))
                    fig_count += 1
                continue
            fig_count += 1
            parts.append(block)
        else:
            if p_count >= max_p:
                continue
            if len(block) > p_chars:
                cut = block[:p_chars]
                cut = cut[: cut.rfind(".") + 1] if "." in cut[100:] else cut
            else:
                cut = block
            p_count += 1
            parts.append(cut)

    return parts


def source_docs() -> list[str]:
    """교안 원문 — study.html + 지난 회차 조각(data/study-rounds/*.html).

    2026-12-10 경량화 뒤로는 최근 2회차만 study.html 안에 있고, 그 이전 회차는
    data/study-rounds/<회차>.html 로 나뉘어 있다. 절 색인은 둘 다 읽어야
    지난 회차 문제의 [📚 해당 절 보기]가 계속 열린다.
    """
    docs = [SRC.read_text(encoding="utf-8")]
    frag_dir = ROOT / "data" / "study-rounds"
    if frag_dir.is_dir():
        for f in sorted(frag_dir.glob("*.html")):
            try:
                docs.append(f.read_text(encoding="utf-8"))
            except OSError:
                continue
    return docs


def collect_sections() -> tuple[list[dict], list[dict]]:
    """study.html 과 조각 파일을 훑어 (회차, 절) 원자료를 모은다."""
    rounds_raw = []
    seen: set[str] = set()
    for src in source_docs():
      for rm in ROUND_RE.finditer(src):
        round_id = rm.group(1)
        if round_id in seen:
            continue
        seen.add(round_id)
        tail = src[rm.end():]
        nxt = ROUND_RE.search(tail)
        panel = tail[: nxt.start()] if nxt else tail
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", panel, re.S)
        label = text_of(h1.group(1))[:120] if h1 else round_id
        secs = []
        for sm in SEC_RE.finditer(panel):
            sec_id = sm.group(1)
            body = sm.group(2)
            hm = H2_RE.search(body)
            if not hm:
                continue
            head = hm.group(1)
            snm = SN_RE.search(head)
            if not snm:
                continue
            num = snm.group(1)
            title = text_of(SN_RE.sub("", head))
            if not title:
                continue
            body_text = text_of(body)
            codes = []
            for code in re.findall(r"(?:NFTC|NFPC|NFSC)\s*[0-9]{3}[A-Z]?", text_of(body)):
                c = code.replace(" ", "")
                if c not in codes:
                    codes.append(c)
            freq: dict[str, int] = {}
            for t in tokens(body_text):
                freq[t] = freq.get(t, 0) + 1
            secs.append(
                {
                    "num": num,
                    "id": sec_id,
                    "title": title,
                    "head_tokens": list(dict.fromkeys(tokens(title))),
                    "bold": bold_terms(body),
                    "codes": codes,
                    "freq": freq,
                    "html": "".join(pick_blocks(body)),
                }
            )
        if secs:
            rounds_raw.append({"round": round_id, "label": label, "sections": secs})
    return rounds_raw


def build() -> dict:
    rounds_raw = collect_sections()
    flat = [s for r in rounds_raw for s in r["sections"]]

    # 문서빈도 — 이 말이 몇 개 절에 나오는가 (제목 + 본문 어디든)
    df: dict[str, int] = {}
    for s in flat:
        seen = set(s["head_tokens"]) | set(s["freq"].keys()) | set(s["bold"])
        for t in seen:
            df[t] = df.get(t, 0) + 1

    rounds = []
    for r in rounds_raw:
        sections = []
        for s in r["sections"]:
            head = [t for t in s["head_tokens"] if df.get(t, 0) <= HEAD_DF and t not in HEAD_STOP]
            bold = [t for t in s["bold"] if df.get(t, 0) <= BOLD_DF and t not in head]
            body = [
                (t, n) for t, n in s["freq"].items()
                if n >= BODY_MIN_FREQ and len(t) >= 2 and df.get(t, 0) <= KW_DF
                and t not in head and t not in bold and len(t) >= 2
            ]
            body.sort(key=lambda kv: (-kv[1], -len(kv[0])))
            kw: list[str] = []
            for t in head:
                if t not in kw:
                    kw.append(t)
            for t in bold:
                if t not in kw:
                    kw.append(t)
            for t, _ in body:
                if len(kw) >= MAX_KW:
                    break
                if t not in kw:
                    kw.append(t)
            sections.append(
                {
                    "round": r["round"],
                    "num": s["num"],
                    "id": s["id"],
                    "title": s["title"],
                    "head": head[:10],
                    "bold": bold[:16],
                    "codes": s["codes"][:8],
                    "keywords": kw,
                    "html": s["html"],
                }
            )
        # 회차 주제어 — 회차 제목 + 이 회차 절 제목의 낱말 중 다른 회차에 드문 말
        #   fx.js 는 문제가 이 주제어와 하나도 닿지 않으면 그 회차 절로는 매칭하지 않는다.
        label_df: dict[str, int] = {}
        for other in rounds_raw:
            for t in set(tokens(other["label"])):
                label_df[t] = label_df.get(t, 0) + 1
        topic: list[str] = []
        for t in tokens(r["label"]):
            if df.get(t, 0) <= 14 and t not in topic and label_df.get(t, 0) <= 2:
                topic.append(t)
        for s in r["sections"]:
            for t in tokens(s["title"]):
                if df.get(t, 0) <= 3 and t not in topic:
                    topic.append(t)
        rounds.append(
            {
                "round": r["round"],
                "label": r["label"],
                "topic": topic[:16],
                "sections": sections,
            }
        )

    flat_out = [s for r in rounds for s in r["sections"]]
    return {
        "schema": "fire-quiz/study-sections@2",
        "source": "study.html",
        "generated": __import__("datetime").datetime.now(
            __import__("datetime").timezone(__import__("datetime").timedelta(hours=9))
        ).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "count": len(flat_out),
        "rounds": rounds,
    }


def build_days(data: dict) -> dict:
    """홈(3·7일 복습)·오답노트(단원 이름)가 쓰는 가벼운 사본.

    data/study-sections.json 은 절 본문 메타까지 담아 500 KB가 넘는다.
    홈은 회차 이름과 단원 번호·제목만 있으면 되므로 15 KB 짜리 목록을 따로 둔다.
    """
    rounds = []
    for r in data.get("rounds", []):
        rounds.append({
            "round": r.get("round", ""),
            "label": r.get("label", ""),
            "topic": r.get("topic", []),
            "units": [
                {"num": s.get("num", ""), "id": s.get("id", ""), "title": s.get("title", "")}
                for s in r.get("sections", [])
            ],
        })
    return {
        "schema": "fire-quiz/study-days@1",
        "note": "홈·오답노트가 3·7일 복습과 단원 이름을 읽는 가벼운 목록. tools/build_study_sections.py 가 data/study-sections.json 과 함께 만든다.",
        "generated": data.get("generated"),
        "count": len(rounds),
        "rounds": rounds,
    }


def main(argv: list[str]) -> int:
    data = build()
    if not data["count"]:
        print("절을 하나도 찾지 못했습니다 — study.html 형식을 확인하세요", file=sys.stderr)
        return 1
    if "--check" in argv:
        for r in data["rounds"]:
            print(f"{r['round']} · 절 {len(r['sections'])}개 · 주제 {r['topic']} · {r['label'][:40]}")
            for s in r["sections"]:
                print(f"   {s['num']} {s['title'][:34]} | head={s['head']} | codes={s['codes']} | kw={s['keywords'][:12]}")
        total = len(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        print(f"전체 {data['count']}절 · {total/1024:.0f} KB (쓰지 않음)")
        return 0
    DST.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    DAYS.write_text(json.dumps(build_days(data), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total = DST.stat().st_size
    print(f"저장 {DST.relative_to(ROOT)} · {data['count']}절 · {total/1024:.0f} KB")
    for r in data["rounds"]:
        print(f"  {r['round']} · {len(r['sections'])}절 · 주제 {r['topic']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
