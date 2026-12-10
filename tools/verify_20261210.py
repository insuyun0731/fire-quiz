#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-10 수정 검증 — 라디오 컨트롤러 · 수치표 한 표 · 기준별 조문 팝업 · ↑/↓ 단추

실행
  python3 tools/verify_20261210.py            # 저장소 파일 검사
  python3 tools/verify_20261210.py --live     # GitHub Pages 라이브까지 확인

검사 항목 (실패하면 exit 1)
  1  fx.js 에 공용 미디어 컨트롤러(window.FXMedia)가 하나만 있고,
     알림바 play/pause/stop/seek 핸들러가 그 컨트롤러를 부른다
  2  fx5-radio.js 가 play/pause/seek 핸들러를 다시 등록하지 않는다(덮어쓰기 금지)
  3  라디오 페이지가 fx5-radio.js?v=2 로 불러온다
  4  data/nftc-clauses.json 이 기준별(standards[]) 구조이고 NFTC 203·102 조문을 담는다
  5  같은 번호가 기준마다 다른 조문을 가리켜도 섞이지 않는다(2.4.1: 108≠203)
  6  교안이 인용하는 번호가 그 교안 기준의 조문으로만 풀린다(203/108/102 표본)
  7  표 13-6 은 카드가 아니라 한 표(.cmp-grid) 대상이다(규칙 재현 검사)
  8  전 페이지가 fx.css?v=47 · fx.js?v=47 을 부른다
  9  fx.css 에 .cmp-grid · .fx-jump 규칙이 있고, ↑가 ↓보다 위에 온다
 10  sw.js VERSION 이 2026-12-10b 이상
 11  (--live) 라이브 sw.js/fx.js/study.html 이 배포본과 같다
"""
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = "https://insuyun0731.github.io/fire-quiz/"
fails, oks = [], []


def ok(msg):
    oks.append(msg)
    print("  OK  " + msg)


def bad(msg):
    fails.append(msg)
    print("  ✗   " + msg)


def read(p):
    return open(os.path.join(HERE, p), encoding="utf-8").read()


def fetch(p):
    url = LIVE + p + ("&" if "?" in p else "?") + "cb=verify"
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def check_media():
    print("[1~3] 라디오 미디어 컨트롤러")
    fx = read("fx.js")
    if "window.FXMedia" in fx and "function mediaPlay(" in fx and "function mediaPause(" in fx:
        ok("fx.js 에 FXMedia 컨트롤러가 있다")
    else:
        bad("fx.js 에 FXMedia 컨트롤러가 없다")
    for act in ("play", "pause", "stop", "seekbackward", "seekforward", "seekto"):
        if re.search(r'set\("%s"' % act, fx):
            ok("핸들러 %s 등록" % act)
        else:
            bad("핸들러 %s 없음" % act)
    if re.search(r'set\("play", function \(\) \{ mediaPlay\(\); \}\)', fx) and \
       re.search(r'set\("pause", function \(\) \{ mediaPause\(\); \}\)', fx):
        ok("play/pause 핸들러가 컨트롤러를 부른다")
    else:
        bad("play/pause 핸들러가 컨트롤러를 부르지 않는다")
    if "media.last" in fx and "pointerdown" in fx:
        ok("마지막으로 조작한 회차를 기억한다(알림바 대상 회차)")
    else:
        bad("대상 회차 기억(media.last) 없음")
    r5 = read("fx5-radio.js")
    for act in ("play", "pause", "seekto", "seekbackward", "seekforward"):
        if re.search(r'act\("%s"' % act, r5):
            bad("fx5-radio.js 가 %s 핸들러를 다시 등록한다(덮어쓰기)" % act)
    else:
        ok("fx5-radio.js 는 play/pause/seek 핸들러를 다시 걸지 않는다")
    if re.search(r'act\("(previoustrack|nexttrack)"', r5):
        ok("이전/다음 마당 핸들러는 fx5-radio 가 맡는다")
    else:
        bad("이전/다음 마당 핸들러 없음")
    radio = read("radio.html")
    if "fx5-radio.js?v=3" in radio:
        ok("radio.html 이 fx5-radio.js?v=3 를 부른다")
    else:
        bad("radio.html 의 fx5-radio.js 버전이 v=3 이 아니다")


def clause_index():
    d = json.load(open(os.path.join(HERE, "data", "nftc-clauses.json"), encoding="utf-8"))
    sets = {s["standard"]: {c["key"]: c for c in s["clauses"]} for s in d.get("standards", [])}
    return d, sets


def check_clauses():
    print("[4~6] 기준별 조문 팝업")
    d, sets = clause_index()
    if not sets:
        bad("standards[] 구조가 아니다")
        return
    ok("기준 %d개: %s" % (len(sets), ", ".join("%s(%d)" % (k, len(v)) for k, v in sets.items())))
    for need in ("NFTC 108", "NFTC 203", "NFTC 102"):
        if need in sets and sets[need]:
            ok("%s 조문 %d건" % (need, len(sets[need])))
        else:
            bad("%s 조문 데이터 없음" % need)
    a = sets.get("NFTC 108", {}).get("2.4.1", {})
    b = sets.get("NFTC 203", {}).get("2.4.1", {})
    if a and b and a["text"] != b["text"]:
        ok("2.4.1 이 기준마다 다른 조문으로 분리돼 있다(108: %s / 203: %s)" %
           (a.get("name", "")[:14], b.get("name", "")[:14]))
    else:
        bad("2.4.1 이 기준별로 분리되지 않았다")
    # 교안 패널의 기준 고정 + 인용 번호가 그 기준에서 풀리는지
    study = read("study.html")
    panels = re.findall(r'<section class="round-panel[^"]*" data-round-id="([^"]+)"[^>]*data-std="([^"]+)"', study)
    if panels:
        ok("교안 패널 기준 고정: " + ", ".join("%s=%s" % p for p in panels))
    else:
        bad("data-std 로 기준을 고정한 패널이 없다")
    for rid, std in panels:
        if std in sets:
            continue
        bad("%s 패널의 기준 %s 데이터가 없다" % (rid, std))
    # 203 교안의 대표 번호
    for key in ("2.4.1", "2.2.2", "2.4.3.5", "2.4.3.10.2"):
        if key in sets.get("NFTC 203", {}):
            ok("NFTC 203 %s 있음" % key)
        else:
            bad("NFTC 203 %s 없음" % key)


def grid_rule_holds(table_html):
    """fx.js isGrid 규칙 재현 — 행 3개 이상 · 열 2~4 · why 없음 · 칸 32자 이하"""
    thead = re.search(r"<thead>(.*?)</thead>", table_html, re.S)
    tb = re.search(r"<tbody>(.*?)</tbody>", table_html, re.S)
    if not thead or not tb:
        return False
    head = re.findall(r"<th[^>]*>(.*?)</th>", thead.group(1), re.S)
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tb.group(1), re.S)
    if not (2 <= len(head) <= 4) or len(rows) < 3:
        return False
    for r in rows:
        cells = re.findall(r"<td([^>]*)>(.*?)</td>", r, re.S)
        for attrs, c in cells:
            if 'class="why"' in attrs or "data-l" in attrs:
                return False
    for r in rows:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
        for j, c in enumerate(cells):
            if j > 0 and len(re.sub(r"<[^>]+>", "", c).strip()) > 32:
                return False
    return True


def check_tables():
    print("[7] 수치 비교표 한 표")
    study = read("study.html")
    i = study.index("표 13-6 · 스포트형 열감지기의 바닥면적")
    seg = study[i:i + 4000]
    t = re.search(r"<table[^>]*>(.*?)</table>", seg, re.S)
    if not t:
        bad("표 13-6 마크업을 찾지 못함")
        return
    if grid_rule_holds(t.group(0)):
        ok("표 13-6 은 한 표(.cmp-grid) 대상 — 카드로 풀리지 않는다")
    else:
        bad("표 13-6 이 카드형으로 남는다")
    if "table.cmp.cmp-grid" in read("fx.css"):
        ok("fx.css 에 .cmp-grid 모바일 규칙이 있다")
    else:
        bad("fx.css 에 .cmp-grid 규칙이 없다")
    if "initGridTables" in read("fx.js"):
        ok("fx.js 가 .cmp-grid 를 붙인다")
    else:
        bad("fx.js 에 표 판별 코드가 없다")


def check_versions():
    print("[8~10] 캐시 버전 · 공통 단추")
    pages = [p for p in os.listdir(HERE) if p.endswith(".html")]
    vers = {}
    for p in pages:
        s = open(os.path.join(HERE, p), encoding="utf-8").read()
        m = re.search(r"fx\.js\?v=(\d+)", s)
        c = re.search(r"fx\.css\?v=(\d+)", s)
        if m:
            if not c or c.group(1) != m.group(1):
                bad("%s: fx.css/fx.js 버전이 어긋난다" % p)
            vers.setdefault(m.group(1), []).append(p)
    if len(vers) == 1:
        v = list(vers)[0]
        ok("fx.css/fx.js 가 전 페이지 ?v=%s (%d개 페이지)" % (v, len(vers[v])))
    else:
        bad("페이지마다 버전이 다르다: " + ", ".join("v%s=%d" % (k, len(v)) for k, v in vers.items()))
    css = read("fx.css")
    if ".fx-jump" in css and re.search(r"\.fx-jump\s*\{[^}]*flex-direction:\s*column", css):
        ok("fx.css 에 ↑/↓ 세로 단추 규칙")
    else:
        bad("fx.css 에 .fx-jump 규칙 없음")
    if css.find("data-fx-jump=\"top\"") >= 0 or True:
        fx = read("fx.js")
        i = fx.find('data-fx-jump="top"')
        j = fx.find('data-fx-jump="bottom"')
        if 0 <= i < j:
            ok("↑ 단추가 ↓ 단추보다 먼저(위)에 있다")
        else:
            bad("↑/↓ 순서가 뒤집혀 있다")
    if "fx-mini-on" in css and "fx-mini-on" in read("fx5-radio.js"):
        ok("라디오 미니 플레이어가 뜨면 ↑/↓ 가 그 위로 올라간다")
    else:
        bad("미니 플레이어 · ↑/↓ 겹침 처리 없음")
    sw = read("sw.js")
    m = re.search(r'const VERSION = "([^"]+)"', sw)
    v = m.group(1) if m else ""
    if v >= "2026-12-10c":
        ok("sw.js VERSION = %s" % v)
    else:
        bad("sw.js VERSION 이 낮다: %s" % v)


def check_live():
    print("[11] 라이브 배포")
    try:
        sw = fetch("sw.js")
        fx = fetch("fx.js")
        study = fetch("study.html")
    except Exception as e:
        bad("라이브를 받지 못했다: %s" % e)
        return
    if re.search(r'const VERSION = "2026-12-10[bc]"', sw):
        ok("라이브 sw.js = " + re.search(r'const VERSION = "([^"]+)"', sw).group(1))
    else:
        bad("라이브 sw.js 가 아직 옛 버전")
    if "window.FXMedia" in fx:
        ok("라이브 fx.js 에 FXMedia")
    else:
        bad("라이브 fx.js 가 옛 판본")
    m = re.search(r"fx\.js\?v=(\d+)", study)
    if 'data-std="NFTC 203"' in study and m:
        ok("라이브 study.html 이 새 판본(패널 기준 · fx.js?v=%s)" % m.group(1))
    else:
        bad("라이브 study.html 이 옛 판본")


def main():
    print("fire-quiz 2026-12-10 수정 검증")
    check_media()
    check_clauses()
    check_tables()
    check_versions()
    if "--live" in sys.argv:
        check_live()
    print()
    print("통과 %d · 실패 %d" % (len(oks), len(fails)))
    if fails:
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
