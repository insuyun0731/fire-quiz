#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/nftc-clauses.json 을 '기준(NFTC)별' 구조로 다시 만든다.

왜 필요한가
  2026-12-10 버그: 12-09 교안(NFTC 203)의 § 2.4.1 뱃지를 누르면
  NFTC 108(분말소화설비)의 2.4.1(수동식 기동장치) 팝업이 떴다.
  데이터 파일이 NFTC 108 한 기준만 담고 있고, 매칭 키도 조문 번호뿐이라
  기준이 다른 같은 번호가 뒤섞였기 때문이다.

구조
  { "version": …, "standards": [ {standard, title, edition, source, sourceLabel,
    note, clauses:[{key, topic, name, text, point?}]}, … ] }
  조회는 fx.js 의 clauseFind 가 "이 교안의 기준"부터 확인한다.

무엇을 담나
  · NFTC 108 — 기존 정본(요점 포함)을 그대로 유지
  · NFTC 203 — 교안이 인용하는 조문 + 원문 전체(756조 HTML 파싱)
  · NFTC 106·107A·104·105 — study.html 패널이 실제로 인용하는 조문만
    (교안에 뱃지가 붙는 번호만 담아 파일을 가볍게 둔다)
  원문 출처: work/nftc/<코드>.html (WIKI FIRE 수록 본문)

사용
  python3 tools/build_nftc_clauses_multi.py [--nftc-dir ../../nftc]
"""
import argparse
import html
import json
import os
import re
from collections import OrderedDict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "data", "nftc-clauses.json")
STUDY = os.path.join(HERE, "study.html")
NFTCDIR = os.path.normpath(os.path.join(HERE, "..", "nftc"))

# 기준 코드 → 원문 HTML 파일 이름
SRC = {
    "NFTC 102": "102", "NFTC 103": "103", "NFTC 104": "104", "NFTC 105": "105",
    "NFTC 106": "106", "NFTC 107A": "107a", "NFTC 203": "203",
    "NFTC 501": "501", "NFTC 501A": "501a", "NFTC 605": "605", "NFTC 607": "607",
}
# 데이터를 만들 기준 — 교안(study.html) 패널이 이름을 부르는 기준 가운데
# 원문 HTML 이 있는 것 전부 + NFTC 203(전체).  인용된 번호만 담는다.
FULL = {"NFTC 203"}          # 전체 조문을 담을 기준(나머지는 인용된 번호만)

# ── NFTC 203 — 교안이 실제로 인용하는 조문의 짧은 이름 ──────────────
LABEL203 = {
    "2.1.1": ("경계구역 — 600 ㎡·한 변 50 m", "경계구역 설정"),
    "2.1.2": ("경계구역 — 계단·승강로 등 별도 구역", "계단·승강로 경계구역(높이 45 m)"),
    "2.2.2": ("수신기 — 축적기능 등", "축적기능 등이 있는 수신기(40 ㎡·2.3 m)"),
    "2.2.3": ("수신기 — 설치기준", "수신기 설치기준"),
    "2.2.3.7": ("수신기 — 조작 스위치 높이", "조작 스위치 0.8~1.5 m"),
    "2.3.1": ("중계기 — 설치기준", "중계기 설치기준"),
    "2.4.1": ("감지기 — 부착 높이별 종류(표 2.4.1)", "부착 높이에 따른 감지기 종류·단서"),
    "2.4.2": ("감지기 — 연기감지기 설치장소", "연기감지기를 설치할 장소"),
    "2.4.3": ("감지기 — 설치기준", "감지기 설치기준(축적기능 없는 것)"),
    "2.4.3.2": ("감지기 — 천장·반자 설치", "천장·반자에 설치(지하주차장 보)"),
    "2.4.3.5": ("감지기 — 스포트형 열감지기 바닥면적(표 2.4.3.5)", "스포트형 열감지기 바닥면적"),
    "2.4.3.10.1": ("감지기 — 연기감지기 바닥면적(표 2.4.3.10.1)", "연기감지기 바닥면적"),
    "2.4.3.10.2": ("감지기 — 복도·계단의 거리 기준", "복도 30 m·계단 15 m마다 1개"),
    "2.4.5": ("감지기 — 설치제외 장소", "감지기를 설치하지 않을 수 있는 장소"),
    "2.4.6": ("감지기 — 적응성 있는 감지기(표 2.4.6)", "표 2.4.6에 따른 감지기"),
    "2.5.1": ("음향장치 — 설치기준", "음향장치 설치기준"),
    "2.5.1.4": ("음향장치 — 구조·성능(90 dB)", "1 m에서 90 dB 이상"),
    "2.5.2": ("시각경보장치 — 설치기준", "시각경보장치 설치기준"),
    "2.6.1": ("발신기 — 설치기준", "발신기 설치기준"),
    "2.7.2": ("전원 — 비상전원 60분+10분", "비상전원(감시 60분·경보 10분)"),
    "2.8.1": ("배선 — 설치기준", "배선 설치기준"),
    "표 2.4.1": ("표 — 부착 높이에 따른 감지기의 종류", "표 2.4.1"),
    "표 2.4.3.5": ("표 — 스포트형 열감지기의 바닥면적", "표 2.4.3.5"),
    "표 2.4.3.10.1": ("표 — 연기감지기의 바닥면적", "표 2.4.3.10.1"),
}

# 표는 원문 페이지에 표 자체가 실려 있지 않아, 교안(표 13-4·13-6·13-5)에
# 옮겨 적은 값을 그대로 쓴다. 값이 바뀌면 여기와 교안을 함께 고친다.
TABLE203 = {
    "표 2.4.1": (
        "| 부착 높이 | 설치할 수 있는 감지기 |\n"
        "| 4 m 미만 | 차동식(스포트형·분포형), 보상식 스포트형, 정온식(스포트형·감지선형), 이온화식·광전식(스포트형·분리형·공기흡입형), 열복합형, 연기복합형, 열연기복합형, 불꽃감지기 |\n"
        "| 4 m 이상 8 m 미만 | 위 계열 가운데 정온식(스포트형·감지선형)은 특종·1종, 이온화식·광전식은 1종·2종으로 좁혀진다 |\n"
        "| 8 m 이상 15 m 미만 | 차동식 분포형, 이온화식 1·2종, 광전식 1·2종, 연기복합형, 불꽃감지기 |\n"
        "| 15 m 이상 20 m 미만 | 이온화식 1종, 광전식 1종, 연기복합형, 불꽃감지기 |\n"
        "| 20 m 이상 | 불꽃감지기, 광전식(분리형·공기흡입형) 중 아날로그방식(공칭감지농도 하한 감광율 5 %/m 미만) |"
    ),
    "표 2.4.3.5": (
        "| 감지기 | 4 m 미만 내화/기타 | 4 m 이상 8 m 미만 내화/기타 |\n"
        "| 차동식스포트형 1종 | 90 / 50 ㎡ | 45 / 30 ㎡ |\n"
        "| 차동식스포트형 2종 | 70 / 40 ㎡ | 35 / 25 ㎡ |\n"
        "| 보상식스포트형 1종 | 90 / 50 ㎡ | 45 / 30 ㎡ |\n"
        "| 보상식스포트형 2종 | 70 / 40 ㎡ | 35 / 25 ㎡ |\n"
        "| 정온식스포트형 특종 | 70 / 40 ㎡ | 35 / 25 ㎡ |\n"
        "| 정온식스포트형 1종 | 60 / 30 ㎡ | 30 / 15 ㎡ |\n"
        "| 정온식스포트형 2종 | 20 / 15 ㎡ | — |"
    ),
    "표 2.4.3.10.1": (
        "| 부착 높이 | 1종 및 2종 | 3종 |\n"
        "| 4 m 미만 | 150 ㎡마다 1개 이상 | 50 ㎡마다 1개 이상 |\n"
        "| 4 m 이상 20 m 미만 | 75 ㎡마다 1개 이상 | — (3종은 4 m 미만 전용) |"
    ),
}

POINT203 = {
    "2.2.2": "‘40 ㎡ 미만·2.3 m 이하’ 두 조건과 축적기능이 한 조문이다. 단서(2.4.1)에 따른 감지기를 둔 곳은 예외다.",
    "2.4.1": "본문은 표 2.4.1(부착 높이별 종류), 단서는 불꽃·정온식감지선형·분포형·복합형·광전식분리형·아날로그·다신호·축적방식 8종 가운데 적응성 있는 것을 고르라는 뜻이다. 이 단서가 2.2.2·2.4.2·2.4.6의 예외로 되풀이된다.",
    "2.4.3.10.2": "복도·통로는 30 m(3종 20 m), 계단·경사로는 수직거리 15 m(3종 10 m)마다 1개. 경계구역 높이 45 m와 다른 축의 숫자다.",
    "2.7.2": "감시 60분 후 경보 10분 — 두 시간을 붙여 외운다. 상용전원이 축전지이거나 무선식이면 예외다.",
}


# ── study.html: 패널마다 언급한 기준과 인용한 조문 번호 ─────────────
def study_citations():
    src = open(STUDY, encoding="utf-8").read()
    panels = [(m.start(), m.group(1)) for m in re.finditer(
        r'<section class="round-panel[^"]*" data-round-id="([^"]+)"', src)]
    panels.append((len(src), "END"))
    out = []
    for i in range(len(panels) - 1):
        s, rid = panels[i]
        e = panels[i + 1][0]
        seg = src[s:e]
        arts = re.findall(r'<article class="card[^"]*"[^>]*>(.*?)</article>', seg, re.S)
        txt = re.sub(r"<[^>]+>", " ", " ".join(arts))
        codes = list(OrderedDict.fromkeys("NFTC " + c for c in re.findall(r"NFTC\s*(\d{3}[A-Z]?)", txt)))
        keys = set()
        for m in re.finditer(r"[(（]\s*((?:\d+\.){2,}\d+(?:\s*[~∼\-]\s*(?:\d+\.){2,}\d+)?)\s*[)）]", txt):
            keys.add(m.group(1))
        for m in re.finditer(r"표\s?((?:\d+\.)+\d+)", txt):
            keys.add("표 " + m.group(1))
        out.append({"round": rid, "codes": codes, "keys": keys})
    return out


def parse_std(path):
    """원문 HTML → {key: {text, section}}"""
    src = open(path, encoding="utf-8").read()
    ms = list(re.finditer(r'<(h2|h3|div) class="cl (d\d)" id="p([0-9.]+)"><a class="num"[^>]*>([^<]+)</a>', src))
    out, section, order = {}, "", []
    for i, m in enumerate(ms):
        key, dep = m.group(3), m.group(2)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(src)
        body = src[m.start():end]
        body = body[m.end() - m.start():]
        body = re.sub(r"<br\s*/?>", "\n", body)
        body = re.sub(r"</(div|p|li)>", "\n", body)
        txt = html.unescape(re.sub(r"<[^>]+>", "", body))
        txt = re.sub(r"[ \t\u00a0]+", " ", txt)
        text = "\n".join(ln.strip() for ln in txt.split("\n") if ln.strip())
        if dep in ("d1", "d2"):
            section = text
            continue
        if not text or key in out:
            continue
        out[key] = {"text": text, "section": section}
        order.append(key)
    return out, order, src


def meta_of(code, src):
    m = re.search(r'<p class="meta">(.*?)</p>', src, re.S)
    edition = ""
    if m:
        raw = html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
        e = re.search(r"\[시행[^\]]*\][^·]*", raw)
        if e:
            edition = re.sub(r"\s+", " ", e.group(0)).strip()
    t = re.search(r"<title>([^<|]*)", src)
    title = t.group(1).strip() if t else code
    c = re.search(r'<link rel="canonical" href="([^"]+)"', src)
    return {"title": title, "edition": edition, "source": c.group(1) if c else ""}


def sort_tuple(key):
    parts = []
    for p in re.split(r"[.~]", StringKey(key).replace("표 ", "")):
        parts.append((0, int(p)) if p.isdigit() else (1, 0))
    return parts


def StringKey(x):
    return str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nftc-dir", default=NFTCDIR)
    args = ap.parse_args()

    old = json.load(open(OUT, encoding="utf-8"))
    if "standards" in old:
        s108 = [s for s in old["standards"] if s["standard"] == "NFTC 108"][0]
    else:
        s108 = {
            "standard": "NFTC 108",
            "title": old.get("title", "분말소화설비의 화재안전기술기준(NFTC 108)"),
            "edition": old.get("edition", "국립소방연구원공고 제2023-3호 · 시행 2023. 2. 10."),
            "source": old.get("source", ""),
            "sourceLabel": "국가법령정보센터 원문",
            "note": old.get("note", ""),
            "clauses": old.get("clauses", []),
        }
    s108.setdefault("sourceLabel", "국가법령정보센터 원문")

    cites = study_citations()
    mentioned = OrderedDict()
    for c in cites:
        for code in c["codes"]:
            if code in SRC and c["keys"]:
                mentioned[code] = True
    WANTED = [c for c in mentioned if os.path.exists(os.path.join(args.nftc_dir, SRC[c] + ".html"))]
    for extra in ("NFTC 203",):
        if extra not in WANTED:
            WANTED.append(extra)
    # 기준별로 담을 조문 번호 — 그 기준을 언급한 패널이 인용한 번호 가운데 실제로 있는 것
    parsed = {}
    for std in WANTED:
        code = SRC[std]
        path = os.path.join(args.nftc_dir, code + ".html")
        if not os.path.exists(path):
            print("skip (원문 없음):", std)
            continue
        clauses, order, raw = parse_std(path)
        parsed[std] = (clauses, order, meta_of(std, raw))

    wanted_keys = {std: set() for std in parsed}
    for c in cites:
        for std in c["codes"]:
            if std not in parsed:
                continue
            clauses = parsed[std][0]
            for k in c["keys"]:
                if k in clauses:
                    wanted_keys[std].add(k)
                    continue
                # "2.6.1.1~2.6.1.4" 처럼 범위로 인용한 번호 — 낱개 조문을 이어 붙인다
                if "~" in k:
                    parts = [x.strip() for x in k.split("~") if x.strip()]
                    if parts and all(x in clauses for x in parts):
                        joined = "\n".join(
                            "%s  %s" % (x, clauses[x]["text"]) for x in parts
                        )
                        clauses[k] = {"text": joined, "section": clauses[parts[0]]["section"]}
                        if k not in parsed[std][1]:
                            parsed[std][1].append(k)
                        wanted_keys[std].add(k)

    standards = [s108]
    for std, (clauses, order, meta) in parsed.items():
        keys = order if std in FULL else [k for k in order if k in wanted_keys[std]]
        rows = []
        for k in keys:
            info = clauses[k]
            label = LABEL203.get(k) if std == "NFTC 203" else None
            row = {
                "key": k,
                "topic": (label[0] if label else info["section"]),
                "name": (label[1] if label else ""),
                "text": info["text"],
            }
            if std == "NFTC 203" and k in POINT203:
                row["point"] = POINT203[k]
            rows.append(row)
        if std == "NFTC 203":
            for k, text in TABLE203.items():
                label = LABEL203[k]
                rows.append({"key": k, "topic": label[0], "name": label[1], "text": text})
        rows.sort(key=lambda r: sort_tuple(r["key"]))
        name = meta["title"] or std
        if not name.startswith(std):
            name = "%s — %s" % (std, name)
        standards.append({
            "standard": std,
            "title": name,
            "edition": meta["edition"],
            "source": meta["source"],
            "sourceLabel": std + " 원문 보기",
            "note": "조문 본문은 원문 그대로, 요점(point)은 원문이 아닌 해설이다.",
            "clauses": rows,
        })

    data = {
        "version": "20261210b",
        "note": "기준(NFTC)별 조문 원문. 교안(회차)의 기준에 맞는 조문만 뱃지·팝업에 쓴다.",
        "standards": standards,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("standards:", [(s["standard"], len(s["clauses"])) for s in standards])
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
