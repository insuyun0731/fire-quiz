#!/usr/bin/env python3
"""제5화 전용 고정 주소(preview-1205.html) 만들기 — 한 번 쓰고 남기는 스크립트.

  · preview-1205.html : preview.html(제5화) 사본 + 12-05 칩을 자기 자신으로
  · 모든 회차 페이지   : 발행호 '12-05' 칩 href 를 preview-1205.html 로
  · preview-1204-2     : 하단(과 상단) '다음 화 · 제5화' 링크를 preview-1205.html 로
  · sw.js              : CORE_URLS 에 preview-1205.html 추가 + VERSION 올림
  · media-manifest.json: 제5화 웹툰 항목 url 을 preview-1205.html 로

    python3 tools/archive_preview_1205.py --check   # 바뀔 줄만 확인
    python3 tools/archive_preview_1205.py --write   # 실제 반영
"""
import re
import sys

ARCHIVE = "preview-1205.html"
PAGES = [
    "preview-1129.html", "preview-1130.html", "preview-1201.html", "preview-1202.html",
    "preview-1203.html", "preview-1204-1.html", "preview-1204-2.html", "preview.html",
    ARCHIVE,
]
TITLE_1205 = "12-05 예습 · 제5화 거품이 덮는 시간"

OLD_LINK_CHIP = ('<a class="nav-badge" href="preview.html" title="%s">12-05</a>' % TITLE_1205)
NEW_LINK_CHIP = ('<a class="nav-badge" href="%s" title="%s">12-05</a>' % (ARCHIVE, TITLE_1205))

OLD_ACTIVE_CHIP = (
    '<span class="nav-badge active" aria-current="page" title="%s">12-05 '
    '<span class="now">지금</span></span>' % TITLE_1205
)
# 지금 회차 표시는 유지하되, 주소는 고정 아카이브를 가리킨다.
NEW_ACTIVE_CHIP_ARCHIVE = (
    '<a class="nav-badge active" href="%s" aria-current="page" title="%s">12-05 '
    '<span class="now">지금</span></a>' % (ARCHIVE, TITLE_1205)
)
NEW_ACTIVE_CHIP_LATEST = (
    '<a class="nav-badge active" href="%s" title="%s">12-05 '
    '<span class="now">지금</span></a>' % (ARCHIVE, TITLE_1205)
)

OLD_NEXT = ('<a class="ep-nav-link" href="preview.html">다음 화 · 제5화 거품이 덮는 시간 →</a>')
NEW_NEXT = ('<a class="ep-nav-link" href="%s">다음 화 · 제5화 거품이 덮는 시간 →</a>' % ARCHIVE)


def patch_page(name, s):
    before = s
    if name == ARCHIVE:
        s = s.replace(OLD_ACTIVE_CHIP, NEW_ACTIVE_CHIP_ARCHIVE)
    elif name == "preview.html":
        s = s.replace(OLD_ACTIVE_CHIP, NEW_ACTIVE_CHIP_LATEST)
    else:
        s = s.replace(OLD_LINK_CHIP, NEW_LINK_CHIP)
    if name == "preview-1204-2.html":
        s = s.replace(OLD_NEXT, NEW_NEXT)
        # 상단 회차 이동에도 '다음 화'를 둔다(제3화 → 제4화 페이지와 같은 모양).
        old_top = ('href="preview-1204-1.html">← 이전 화 · 제3화 물이 오는 시간</a>'
                   '<button type="button" class="fxr-btn fxr-page-btn"')
        new_top = ('href="preview-1204-1.html">← 이전 화 · 제3화 물이 오는 시간</a>'
                   '<a class="ep-nav-link" href="%s">다음 화 · 제5화 거품이 덮는 시간 →</a>'
                   '<button type="button" class="fxr-btn fxr-page-btn"' % ARCHIVE)
        s = s.replace(old_top, new_top)
    return s, s != before


def patch_sw(s):
    if '"./preview-1205.html"' not in s:
        s = s.replace('  "./preview.html",\n', '  "./preview.html",\n  "./%s",\n' % ARCHIVE, 1)
    m = re.search(r'const VERSION = "([^"]+)";', s)
    if m and m.group(1) == "2026-12-05b":
        s = s.replace('const VERSION = "2026-12-05b";', 'const VERSION = "2026-12-05c";', 1)
    return s


def patch_manifest(s):
    old = ('"key": "webtoon:2026-12-04-ep5",')
    i = s.find(old)
    if i < 0:
        return s
    seg = s[i:i + 600]
    seg2 = seg.replace('"url": "preview.html"', '"url": "%s"' % ARCHIVE, 1)
    return s[:i] + seg2 + s[i + 600:]


def main(write=False):
    changes = 0
    for name in PAGES:
        s = open(name, encoding="utf-8").read()
        s2, changed = patch_page(name, s)
        if changed:
            changes += 1
            print("patch:", name)
            if write:
                open(name, "w", encoding="utf-8").write(s2)
        else:
            print("  skip:", name)

    for name, fn in (("sw.js", patch_sw), ("media-manifest.json", patch_manifest)):
        s = open(name, encoding="utf-8").read()
        s2 = fn(s)
        if s2 != s:
            changes += 1
            print("patch:", name)
            if write:
                open(name, "w", encoding="utf-8").write(s2)
        else:
            print("  skip:", name)
    print(("WROTE %d files" if write else "WOULD WRITE %d files") % changes)


if __name__ == "__main__":
    main("--write" in sys.argv[1:])
