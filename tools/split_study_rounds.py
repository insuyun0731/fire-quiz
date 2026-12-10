#!/usr/bin/env python3
"""study.html 의 과거 회차 패널을 data/study-rounds/<회차>.html 로 나눈다.

    python3 tools/split_study_rounds.py            # 계획만 보여 준다(--check 와 같다)
    python3 tools/split_study_rounds.py --apply    # 실제로 나누고 study.html 을 고친다

무엇을 하는가 (2026-12-10 신설)
  · 최근 2회차 패널은 study.html 안에 그대로 둔다 — 첫 화면은 늘 최신 교안이라
    바로 보여야 하고, 그다음 회차(어제)도 약점 점프·검수표가 바로 닿아야 한다.
  · 그보다 오래된 회차 패널은 <section class="round-panel" data-round-id="…"> 째로
    data/study-rounds/<회차>.html 로 옮기고, study.html 에는 빈 껍데기만 남긴다.
      <section class="round-panel hidden" data-round-id="…" data-lazy="…" hidden>불러오는 중…</section>
    화면(study.html 안의 FQROUNDS 로더)이 그 회차를 열 때만 fetch 로 받아 채운다.
  · 회차별 (제목 + 절 목록) 색인을 <script type="application/json" id="fq-rounds-index">
    에 넣는다. 회차 칩 제목(rt-t)과 '약점 절 점프'가 패널을 열지 않고도 회차를 알기 위해서다.
  · 이미 나눈 회차는 건드리지 않는다(껍데기에는 data-lazy 가 있다). 새 회차가 올라오면
    이 스크립트를 다시 돌려 세 번째 회차를 자동으로 내보내면 된다.

주의
  · 패널 안의 <script>·<style> 은 그대로 옮긴다(조각을 넣을 때 로더가 다시 실행한다).
  · 들여쓰기만 정리하고 글자는 건드리지 않는다(줄바꿈은 보존).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "study.html"
OUT_DIR = ROOT / "data" / "study-rounds"
KEEP_INLINE = 2          # 최근 몇 회차를 문서 안에 남길지

OPEN = '<section class="round-panel'
ROUND_ID = re.compile(r'data-round-id="([0-9]{4}-[0-9]{2}-[0-9]{2})"')
DATA_STD = re.compile(r'data-std="([^"]*)"')
TOK = re.compile(
    r"<!--.*?-->"
    r"|<script\b[^>]*>.*?</script>"
    r"|<style\b[^>]*>.*?</style>"
    r"|</?section\b",
    re.S | re.I,
)
SEC = re.compile(r'<section class="ch-sec" id="([^"]+)">(.*?)</section>', re.S)
H2 = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
SN = re.compile(r'<span class="sn">([0-9]+(?:\.[0-9]+)*)</span>')
TAG = re.compile(r"<[^>]+>")


def text_of(fragment: str) -> str:
    s = TAG.sub(" ", fragment or "")
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", s).strip()


def section_end(s: str, start: int) -> int:
    """start(열린 <section …> 바로 뒤)부터 짝이 맞는 </section> 끝 위치."""
    depth = 1
    pos = start
    while True:
        m = TOK.search(s, pos)
        if not m:
            raise ValueError("패널의 </section> 를 찾지 못했습니다")
        tok = m.group(0)
        low = tok.lower()
        if low.startswith("</section"):
            depth -= 1
            if depth == 0:
                gt = s.find(">", m.start())
                return gt + 1
        elif low.startswith("<section"):
            depth += 1
        pos = m.end()


def find_panels(s: str) -> list[dict]:
    """[{'id','start','end','open','std','html'}] — 문서 순서."""
    out = []
    i = 0
    while True:
        j = s.find(OPEN, i)
        if j < 0:
            break
        k = s.find(">", j)
        if k < 0:
            break
        open_tag = s[j:k + 1]
        m = ROUND_ID.search(open_tag)
        if not m:                      # 주석 속 예시(<section class="round-panel">) 는 건너뛴다
            i = k + 1
            continue
        end = section_end(s, k + 1)
        std = DATA_STD.search(open_tag)
        out.append({
            "id": m.group(1),
            "start": j,
            "end": end,
            "open": open_tag,
            "std": std.group(1) if std else "",
            "html": s[j:end],
            "lazy": 'data-lazy=' in open_tag,
        })
        i = end
    return out


def round_title(panel: str, round_id: str) -> str:
    """fx.js 의 회차 칩 제목 규칙과 같게 — .ch-cover h1 → h1 → 그 안의 em."""
    m = re.search(r'<div class="ch-cover">.*?<h1[^>]*>(.*?)</h1>', panel, re.S)
    if not m:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", panel, re.S)
    if not m:
        return ""
    inner = m.group(1)
    em = re.search(r"<em[^>]*>(.*?)</em>", inner, re.S)
    return text_of(em.group(1) if em else inner)[:80]


def panel_sections(panel: str) -> list[dict]:
    out = []
    for sec in SEC.finditer(panel):
        sec_id, body = sec.group(1), sec.group(2)
        h2 = H2.search(body)
        if not h2:
            continue
        sn = SN.search(h2.group(1))
        if not sn:
            continue
        title = text_of(SN.sub("", h2.group(1)))
        if not title:
            continue
        out.append({"num": sn.group(1), "id": sec_id, "title": title[:60]})
    return out


def dedent(block: str) -> str:
    """공통 들여쓰기만 걷어 낸다(줄바꿈 보존)."""
    lines = block.split("\n")
    pads = [len(l) - len(l.lstrip(" ")) for l in lines if l.strip()]
    cut = min(pads) if pads else 0
    return "\n".join(l[cut:].rstrip() if l.strip() else "" for l in lines)


def shell(round_id: str, std: str, src: str) -> str:
    attrs = f'class="round-panel hidden" data-round-id="{round_id}"'
    if std:
        attrs += f' data-std="{std}"'
    attrs += f' data-lazy="{src}" hidden'
    return (
        f"<section {attrs}>"
        f'<p class="round-loading">{round_id} 교안을 불러오는 중…</p>'
        "</section>"
    )


def index_block(index: dict) -> str:
    body = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/json" id="fq-rounds-index">' + body + "</script>"


def read_index(s: str) -> dict:
    m = re.search(r'<script type="application/json" id="fq-rounds-index">(.*?)</script>', s, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(1) or "{}")
    except json.JSONDecodeError:
        return {}


def main(argv: list[str]) -> int:
    apply = "--apply" in argv
    s = SRC.read_text(encoding="utf-8")
    panels = find_panels(s)
    if not panels:
        print("회차 패널을 찾지 못했습니다 — study.html 형식을 확인하세요", file=sys.stderr)
        return 1

    order = [p["id"] for p in panels]                 # 문서 순서 = 최신 먼저
    keep = set(order[:KEEP_INLINE])
    old_index = read_index(s)
    old_rounds = old_index.get("rounds") or {}

    index = {"schema": "fire-quiz/study-rounds@1", "rounds": {}}
    todo = []
    for p in panels:
        rid = p["id"]
        entry = {"title": round_title(p["html"], rid)}
        if rid in keep:
            index["rounds"][rid] = entry
            continue
        if p["lazy"]:                                  # 이미 나눈 회차 — 색인만 이어받는다
            prev = old_rounds.get(rid) or {}
            entry["title"] = entry["title"] or prev.get("title") or ""   # 껍데기에는 h1 이 없어 제목을 못 읽는다
            entry["src"] = prev.get("src") or f"data/study-rounds/{rid}.html"
            entry["sections"] = prev.get("sections") or []
            index["rounds"][rid] = entry
            continue
        entry["src"] = f"data/study-rounds/{rid}.html"
        entry["sections"] = panel_sections(p["html"])
        index["rounds"][rid] = entry
        todo.append(p)

    # 지금 문서 안에 남는 회차는 색인의 sections 를 싣지 않는다(DOM 이 정본)
    for rid in keep:
        index["rounds"][rid].pop("sections", None)
        index["rounds"][rid].pop("src", None)

    missing = [rid for rid in old_rounds if rid not in index["rounds"]]
    print(f"회차 {len(panels)}개 · 문서 유지 {sorted(keep)} · 조각으로 내보낼 회차 {len(todo)}개")
    for p in todo:
        e = index["rounds"][p["id"]]
        print(f"  → data/study-rounds/{p['id']}.html  {len(p['html']):>7,}자 · 절 {len(e['sections'])}개 · 제목 {e['title'][:34]}")
    if missing:
        print(f"  색인에서 빠지는 회차: {missing}")
    before, after_est = len(s), len(s) - sum(len(p["html"]) for p in todo)
    print(f"study.html {before/1024:.0f} KB → 약 {after_est/1024:.0f} KB (문자 기준)")

    if not apply:
        print("\n(--apply 로 실행하면 실제로 나눕니다)")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for p in todo:
        frag = dedent(p["html"]).strip() + "\n"
        (OUT_DIR / f"{p['id']}.html").write_text(frag, encoding="utf-8")

    # study.html — 뒤에서부터 치환해야 앞쪽 위치가 흔들리지 않는다
    for p in sorted(todo, key=lambda x: x["start"], reverse=True):
        s = s[: p["start"]] + shell(p["id"], p["std"], f"data/study-rounds/{p['id']}.html") + s[p["end"]:]

    block = index_block(index)
    if re.search(r'<script type="application/json" id="fq-rounds-index">.*?</script>', s, re.S):
        s = re.sub(r'<script type="application/json" id="fq-rounds-index">.*?</script>', lambda _: block, s, count=1, flags=re.S)
    else:
        marker = re.search(r"[ \t]*<script>\s*\n\s*// (?:회차 목록|fq-rounds-loader)", s)
        if not marker:
            print("색인을 넣을 자리(<script> 회차 목록)를 찾지 못했습니다", file=sys.stderr)
            return 1
        s = s[: marker.start()] + "  " + block + "\n" + s[marker.start():]

    SRC.write_text(s, encoding="utf-8")
    print(f"\n저장 · study.html {len(s)/1024:.0f} KB · 조각 {len(todo)}개 → {OUT_DIR.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
