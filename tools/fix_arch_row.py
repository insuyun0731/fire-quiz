#!/usr/bin/env python3
"""발행호(arch-row) 칩 줄을 8개 회차 표준으로 통일하고, 현재 회차 칩이 보이게 스크롤한다.

    python3 tools/fix_arch_row.py          # 미리보기(diff 요약)
    python3 tools/fix_arch_row.py --write  # 실제 반영
"""
import re
import sys

PAGES = [
    "preview-1129.html", "preview-1130.html", "preview-1201.html", "preview-1202.html",
    "preview-1203.html", "preview-1204-1.html", "preview-1204-2.html", "preview-1205-ep5.html", "preview.html",
]

# (파일, 칩 라벨, title) — 지금 회차가 아닌 칩은 링크, 지금 회차는 span[aria-current]
CHIPS = [
    ("preview-1129.html", "11-29", "11-29 발행 · 11-30 예습 (쪽지시험판)"),
    ("preview-1130.html", "11-30", "11-30 발행 · 12-01 예습 (쪽지시험판)"),
    ("preview-1201.html", "12-01", "12-01 발행 · 12-02 예습 (교안판)"),
    ("preview-1202.html", "12-02", "12-02 발행 · 제1화 불의 시간, 사람의 시간"),
    ("preview-1203.html", "12-03", "12-03 발행 · 제2화 연기의 두 얼굴"),
    ("preview-1204-1.html", "12-04 ①", "12-04 예습 · 제3화 물이 오는 시간"),
    ("preview-1204-2.html", "12-04 ②", "12-04 예습 · 제4화 물의 크기"),
    ("preview-1205-ep5.html", "12-05", "12-05 예습 · 제5화 거품이 덮는 시간"),
]

# 칩 줄은 항상 맨 끝(최신 회차)이 보이게 스크롤한다 — 400px 에서 8개가 다 들어가지 않는다.
SCROLL = (
    '<script>document.addEventListener("DOMContentLoaded",function(){'
    'var r=document.querySelector(".arch-row");if(r){r.scrollLeft=r.scrollWidth;}});</script>'
)

OLD_SCROLL_RE = re.compile(
    r'<script>document\.addEventListener\("DOMContentLoaded",function\(\)\{var r=document\.querySelector\("\.arch-row"\);'
    r'if\(r\)\{r\.scrollLeft=r\.scrollWidth;\}\}\);</script>'
)


LATEST = "preview.html"   # 지금 연재 중인 회차 — 여기에만 '지금' 표시


def block(cur):
    lines = ['  <div class="arch-row" role="navigation" aria-label="발행호 이동">',
             '    <span class="lbl">발행호</span>']
    for page, label, title in CHIPS:
        if page == cur or (cur == LATEST and page == "preview-1205-ep5.html"):
            now = ' <span class="now">지금</span>' if cur == LATEST else ""
            lines.append(f'    <span class="nav-badge active" aria-current="page" title="{title}">{label}{now}</span>')
        else:
            lines.append(f'    <a class="nav-badge" href="{page}" title="{title}">{label}</a>')
    lines.append("  </div>")
    return "\n".join(lines)


def main(write=False):
    for page in PAGES:
        s = open(page, encoding="utf-8").read()
        m = re.search(r'[ \t]*<div class="arch-row"[^>]*>.*?</div>', s, re.S)
        if not m:
            print("!! arch-row 없음:", page)
            continue
        new = block(page)
        s2 = s[:m.start()] + new + s[m.end():]
        # 자동 스크롤 스크립트 — 있으면 교체, 없으면 </body> 앞에 추가
        if OLD_SCROLL_RE.search(s2):
            s2 = OLD_SCROLL_RE.sub(SCROLL, s2)
        elif "arch-row\").scrollLeft" not in s2 and SCROLL not in s2:
            s2 = s2.replace("</body>", SCROLL + "\n</body>")
        changed = s2 != s
        # 칩 줄 밖의 자동 스크롤 스크립트가 두 번 들어가지 않게 정리
        print(f"{'CHANGED' if changed else 'same   '} {page}")
        if write and changed:
            open(page, "w", encoding="utf-8").write(s2)


if __name__ == "__main__":
    main("--write" in sys.argv)
