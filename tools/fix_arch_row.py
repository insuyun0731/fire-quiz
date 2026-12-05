#!/usr/bin/env python3
"""발행호(arch-row) 칩 줄을 회차 표준으로 통일하고, 현재 회차 칩이 보이게 스크롤한다.

    python3 tools/fix_arch_row.py          # 미리보기(diff 요약)
    python3 tools/fix_arch_row.py --write  # 실제 반영

2026-12-05: 제5화는 고정 주소 preview-1205.html 을 쓴다. 12-05 칩의 href 는
preview-1205.html 이고, 연재 중인 preview.html 은 그 칩을 '지금'으로 표시한다.
"""
import re
import sys

# (칩이 가리키는 주소, 라벨, title) — 회차가 늘면 여기에 한 줄 추가한다.
CHIPS = [
    ("preview-1129.html", "11-29", "11-29 발행 · 11-30 예습 (쪽지시험판)"),
    ("preview-1130.html", "11-30", "11-30 발행 · 12-01 예습 (쪽지시험판)"),
    ("preview-1201.html", "12-01", "12-01 발행 · 12-02 예습 (교안판)"),
    ("preview-1202.html", "12-02", "12-02 발행 · 제1화 불의 시간, 사람의 시간"),
    ("preview-1203.html", "12-03", "12-03 발행 · 제2화 연기의 두 얼굴"),
    ("preview-1204-1.html", "12-04 ①", "12-04 예습 · 제3화 물이 오는 시간"),
    ("preview-1204-2.html", "12-04 ②", "12-04 예습 · 제4화 물의 크기"),
    ("preview-1205.html", "12-05", "12-05 예습 · 제5화 거품이 덮는 시간"),
]

PAGES = [c[0] for c in CHIPS] + ["preview.html"]

# 페이지마다 '지금'으로 표시할 칩의 주소.
#   자기 회차 페이지는 자기 자신 → span[aria-current] (지금 표시 없음)
#   연재 중 preview.html 은 제5화 고정 주소 → 링크 + '지금'
LATEST = "preview.html"
LATEST_CHIP = "preview-1205.html"
CURRENT = {page: page for page in PAGES}
CURRENT[LATEST] = LATEST_CHIP

# 칩 줄은 항상 맨 끝(최신 회차)이 보이게 스크롤한다 — 400px 에서 다 들어가지 않는다.
SCROLL = (
    '<script>document.addEventListener("DOMContentLoaded",function(){'
    'var r=document.querySelector(".arch-row");if(r){r.scrollLeft=r.scrollWidth;}});</script>'
)

OLD_SCROLL_RE = re.compile(
    r'<script>document\.addEventListener\("DOMContentLoaded",function\(\)\{var r=document\.querySelector\("\.arch-row"\);'
    r'if\(r\)\{r\.scrollLeft=r\.scrollWidth;\}\}\);?</script>'
)


def block(cur):
    target = CURRENT[cur]
    lines = ['  <div class="arch-row" role="navigation" aria-label="발행호 이동">',
             '    <span class="lbl">발행호</span>']
    for href, label, title in CHIPS:
        if href == cur:
            lines.append(f'    <span class="nav-badge active" aria-current="page" title="{title}">{label}</span>')
        elif href == target:
            lines.append(f'    <a class="nav-badge active" href="{href}" title="{title}">{label} '
                         f'<span class="now">지금</span></a>')
        else:
            lines.append(f'    <a class="nav-badge" href="{href}" title="{title}">{label}</a>')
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
        print(f"{'CHANGED' if changed else 'same   '} {page}")
        if write and changed:
            open(page, "w", encoding="utf-8").write(s2)


if __name__ == "__main__":
    main("--write" in sys.argv)
