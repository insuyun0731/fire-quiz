#!/usr/bin/env python3
"""study.html 에 설치된 2026-12-11 회차 패널을 정본 HTML(fire-study-private)의 최신 블록으로 맞춘다.

게시 뒤 정본을 고쳤을 때(12-11 07:00 검수 반영) 패널만 다시 갈아 끼우는 용도.
패널 시작·끝은 <section class="round-panel" data-round-id="2026-12-11"> 짝으로 찾는다.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), "fire-study-private", "drafts", "morning",
                   "study-2026-12-11.final.html")
DST = os.path.join(ROOT, "study.html")

src = open(SRC, encoding="utf-8").read()
dst = open(DST, encoding="utf-8").read()

OPEN = '<section class="round-panel" data-round-id="2026-12-11">'
start = src.index(OPEN)
end = src.index("</main>", start)
block = src[start:end]
block = block[: block.rindex("</section>") + len("</section>")]
block = block.replace(OPEN, '<section class="round-panel" data-round-id="2026-12-11" data-round="2026-12-11">', 1)

# 설치된 패널의 범위 — 중첩 <section> 을 세어 짝이 맞는 </section> 까지
istart = dst.index('<section class="round-panel" data-round-id="2026-12-11"')
pos = dst.index(">", istart) + 1
depth = 1
tok = re.compile(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<!--.*?-->|</?section\b", re.S | re.I)
while True:
    m = tok.search(dst, pos)
    if not m:
        raise SystemExit("패널 끝을 찾지 못했습니다")
    t = m.group(0).lower()
    if t.startswith("</section"):
        depth -= 1
        if depth == 0:
            iend = dst.index(">", m.start()) + 1
            break
    elif t.startswith("<section"):
        depth += 1
    pos = m.end()

old_len = iend - istart
dst = dst[:istart] + block + dst[iend:]
open(DST, "w", encoding="utf-8").write(dst)
print(f"panel replaced: {old_len:,} → {len(block):,} chars · study.html {len(dst.encode('utf-8')):,} bytes")
