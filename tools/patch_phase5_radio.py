#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — radio.html

5번  배속 1.25x·1.5x + 이 마당 반복
13번 회차·마당 키워드 검색
17번 스크롤 미니 플레이어 + ↺15/↻15 + 현재 마당 강조·청취 완료 체크
24번 ⭐ 구간 북마크 + 수면 타이머 + MediaSession(잠금화면·이어폰) + 접이식 수치 비교 미니표
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "radio.html"
src = P.read_text(encoding="utf-8")

old = '''  <script src="fx.js?v=42"></script>
  <script src="fx-offline.js?v=39"></script>'''
new = '''  <script src="fx.js?v=45"></script>
  <script src="fx-offline.js?v=39"></script>
  <script id="fx5-radio" src="fx5-radio.js?v=1" defer></script>'''
assert old in src
src = src.replace(old, new, 1)

# 검색 상자 — 회차 탭 바로 아래
old2 = '''  <main class="container">'''
new2 = '''  <!-- 🔍 라디오 검색 (2026-12-09 5차 13번) — 회차 제목과 마당 본문에서 찾는다 -->
  <div class="container" style="padding-top:8px;">
    <div class="fx5-search" id="rdSearch">
      <div class="fx5-search-box">
        <span aria-hidden="true">🔍</span>
        <input id="rdSearchQ" type="search" inputmode="search" autocomplete="off"
               placeholder="회차·마당 키워드로 찾기 (예: 물분무, 600 ㎡, 교차회로)" aria-label="라디오 검색" />
        <button type="button" class="fx5-search-clear" aria-label="검색어 지우기">✕</button>
      </div>
      <span class="fx5-search-count" id="rdSearchCount">—</span>
    </div>
    <p class="fx5-search-none" id="rdSearchNone">맞는 마당이 없습니다. 검색어를 줄이거나 회차를 바꿔 보세요.</p>
  </div>

  <main class="container">'''
assert old2 in src
src = src.replace(old2, new2, 1)

# 플레이어 카드에 도구가 붙을 자리 표시(스크립트가 채운다)
old3 = '''      <p class="player-hint">재생이 안 되면 아래 버튼으로 파일을 내려받아 휴대폰 음악 앱에서 들으세요. 이동 중 오프라인 재생도 됩니다.</p>'''
assert old3 in src
# 그대로 두고 스크립트가 .audio-wrap 뒤에 삽입한다.

P.write_text(src, encoding="utf-8")
print("radio.html patched")
