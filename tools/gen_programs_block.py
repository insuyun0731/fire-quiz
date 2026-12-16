#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라디오 안내 영역 — data/radio/programs.json + data/radio/songs.json 정본으로
radio.html 의 스타일 블록(PROG-CSS)과 본문 마커(PROG-BEGIN/PROG-END), 페이지 스크립트를 다시 그린다.

    python3 tools/gen_programs_block.py            # radio.html 갱신
    python3 tools/gen_programs_block.py --check    # 지금 radio.html 과 같은지만 확인

2026-12-16(2차) — 화면을 3갈래로 완전히 분리했다(📻 라디오 듣기 / 📅 요일별 편성표 / 🎵 수치 암기송).
  · 상단 3탭 스위치(.rtabs)와 「라디오 듣기」 화면은 radio.html 정적 마크업이다.
    · 이 파일은 「요일별 편성표」(#view-prog)와 「수치 암기송」(#view-song) 두 화면만 PROG 마커 자리에 그린다.
  ① 📅 요일별 편성표 — 빌드 때 HTML 로 박아 둔다(자바스크립트 없이도 보인다).
     요일 카드마다 `.pc-eps[data-eps-for]` 자리만 비워 두고, 그 요일에 방송된 회차(날짜) 버튼은
     페이지 스크립트가 radio.html 의 section.ep 날짜에서 만들어 채운다.
  ② 🎵 수치 암기송  — 음원 앱 모양. 곡 목록은 페이지가 data/radio/songs.json 을 fetch 해 그린다.
     곡은 매일 파일과 JSON 한 줄만 늘리면 되고 radio.html 은 고치지 않는다.
"""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE = ROOT / "radio.html"
DATA = ROOT / "data" / "radio" / "programs.json"
SONGS = ROOT / "data" / "radio" / "songs.json"

CSS_BEGIN = "    /* ══ PROG-CSS BEGIN ══ */"
CSS_END = "    /* ══ PROG-CSS END ══ */"
HTML_BEGIN = "  <!-- ══ PROG-BEGIN ══ -->"
HTML_END = "  <!-- ══ PROG-END ══ -->"
SCRIPT_HEAD = "  <script>\n  /* 라디오 안내"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ── 라인 아이콘 (1.5px, currentColor) — 기본 컬러 이모지를 대신한다 ──────────
DAY_ICONS = {
    "mon": "blueprint", "tue": "flame", "wed": "target", "thu": "clause",
    "fri": "moon", "sat": "ruler", "sun": "paper",
}
ICONS = {
    "blueprint": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><path d="M3.5 9.2h17M9.2 9.2v10.3M12.6 13h4.6M12.6 16h3"/>',
    "flame": '<path d="M12 3c3 3.4 4.8 6 4.8 8.6a4.8 4.8 0 0 1-9.6 0c0-1.7.7-3.2 1.7-4.5.4 1.2 1 2 2 2.5-.3-2.6.2-4.5 1.1-6.6z"/>',
    "target": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.6"/><circle cx="12" cy="12" r="0.8" fill="currentColor" stroke="none"/>',
    "clause": '<path d="M6.2 3.5h7.6l4 4v13H6.2z"/><path d="M13.8 3.5v4h4"/><path d="M9.2 11.6h5.6M9.2 15.1h4"/>',
    "moon": '<path d="M20 13.4A8.2 8.2 0 0 1 10.6 4 8.2 8.2 0 1 0 20 13.4z"/>',
    "ruler": '<rect x="3" y="8.6" width="18" height="6.8" rx="1.6"/><path d="M7.2 8.6v2.8M10.8 8.6v3.6M14.4 8.6v2.8M18 8.6v3.6"/>',
    "paper": '<path d="M4.5 5.5h11.8v14H6.7a2.2 2.2 0 0 1-2.2-2.2z"/><path d="M16.3 8.4h3.2v9.1a2 2 0 0 1-2 2h-1.2"/><path d="M7.6 9.4h5.8M7.6 12.6h5.8M7.6 15.8h3.6"/>',
    "calendar": '<rect x="3.6" y="5.2" width="16.8" height="15" rx="2.4"/><path d="M3.6 9.6h16.8M8.2 3.4v3.4M15.8 3.4v3.4"/>',
    "mic": '<rect x="9.4" y="3.4" width="5.2" height="9.2" rx="2.6"/><path d="M6.6 11.4a5.4 5.4 0 0 0 10.8 0M12 16.8v3.6M9.6 20.4h4.8"/>',
    "note": '<path d="M9.4 17.2V5.6l9.2-1.8v11.4"/><circle cx="6.6" cy="18" r="2.6"/><circle cx="15.8" cy="16.6" r="2.6"/>',
    "signal": '<path d="M4.6 9.4a10 10 0 0 1 14.8 0M7.6 12.6a6 6 0 0 1 8.8 0M10.6 15.8a2.1 2.1 0 0 1 2.8 0"/><circle cx="12" cy="19.2" r="1.1" fill="currentColor" stroke="none"/>',
    "archive": '<rect x="3.4" y="7.6" width="17.2" height="12.6" rx="1.8"/><path d="M2.6 4.4h18.8v3.2H2.6z"/><path d="M9.6 12.4h4.8"/>',
    "clock": '<circle cx="12" cy="12" r="8.4"/><path d="M12 7.4V12l3 1.9"/>',
    "chevron": '<path d="M6.6 9.4l5.4 5.4 5.4-5.4"/>',
}


def ico(name: str, cls: str = "") -> str:
    """심볼 스프라이트를 참조하는 라인 아이콘 한 개."""
    k = f' class="ico {cls}"' if cls else ' class="ico"'
    return f'<svg{k} aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


def build_symbols() -> str:
    parts = ['<svg class="fx-sprite" aria-hidden="true" focusable="false" width="0" height="0" style="position:absolute;overflow:hidden">']
    for name, body in ICONS.items():
        parts.append(f'<symbol id="i-{name}" viewBox="0 0 24 24">{body}</symbol>')
    parts.append("</svg>")
    return "  " + "".join(parts)

def build_css() -> str:
    return f"""{CSS_BEGIN}
    /* ── 라디오 3화면 — 요일별 편성표 · 수치 암기송 (2026-12-16 2차) ──────
       📻 라디오 듣기 / 📅 요일별 편성표 / 🎵 수치 암기송 을 한 번에 하나만 보여 준다.
       상단 스위치(.rtabs)와 듣기 화면은 radio.html 정적 마크업이고, 여기서는 아래 두 화면의
       카드 모양만 그린다. 색은 fx.css 토큰만 쓴다. */
    .rview[hidden] {{ display: none !important; }}
    .prog-bar {{ max-width: 720px; margin: 12px auto 0; padding: 0 14px; }}
    .prog {{
      background: var(--card); border: 1px solid var(--line); border-radius: 18px;
      box-shadow: var(--sh-1); padding: 11px 12px 11px; scroll-margin-top: 72px;
    }}

    /* ① 요일별 편성표 — 방송국 편성표 느낌: 라인 아이콘 · 톤온톤 액티브 · 정돈된 타이포 */
    .prog {{ --seg-on: #1B2330; --seg-on-fg: #FFFFFF; }}
    html[data-theme="dark"] .prog {{ --seg-on: #2E4060; --seg-on-fg: #EEF4FD; }}
    .ico {{ width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; vertical-align: -2px; }}
    .prog-title-row {{ display: flex; align-items: center; justify-content: space-between; gap: 6px 10px; flex-wrap: wrap; }}
    .prog-h {{ margin: 0; font-size: 14px; font-weight: 800; letter-spacing: -.02em; color: var(--ink); display: flex; align-items: center; gap: 6px; }}
    .prog-h .ico {{ width: 15px; height: 15px; color: var(--ink-3); }}
    .prog-today {{
      font-size: 10.5px; font-weight: 700; letter-spacing: -.01em; color: var(--ink-2);
      background: var(--card-soft); border: 1px solid var(--line); border-radius: 999px;
      padding: 3px 10px; white-space: nowrap; max-width: 100%; overflow: hidden; text-overflow: ellipsis;
    }}
    .prog-sub {{ margin: 6px 0 0; font-size: 11.5px; line-height: 1.65; color: var(--ink-3); }}
    .prog-tabs {{
      display: flex; gap: 2px; margin-top: 10px; padding: 4px;
      background: var(--card-soft); border: 1px solid var(--line); border-radius: 14px;
    }}
    .prog-tab {{
      position: relative; flex: 1 1 0; min-width: 0; cursor: pointer; font-family: inherit;
      -webkit-tap-highlight-color: transparent;
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
      padding: 8px 2px 7px; border: 0; border-radius: 10px; background: transparent; color: var(--ink-3);
      transition: background .16s, color .16s;
    }}
    .prog-tab .pt-ico {{ width: 16px; height: 16px; opacity: .7; }}
    .prog-tab b {{ font-size: 13px; font-weight: 800; letter-spacing: -.04em; line-height: 1; color: var(--ink-2); }}
    .prog-tab .tc {{ font-size: 8px; font-weight: 800; letter-spacing: .1em; line-height: 1; color: var(--ink-3); opacity: .85; }}
    .prog-tab .tl {{ display: none; }}
    .prog-tab.is-today::after {{
      content: ""; position: absolute; left: 50%; bottom: 4px; width: 12px; height: 2px;
      margin-left: -6px; border-radius: 2px; background: var(--dc);
    }}
    .prog-tab:hover {{ background: var(--card); color: var(--ink); }}
    .prog-tab:hover b {{ color: var(--ink); }}
    .prog-tab:active {{ transform: none; box-shadow: none; }}
    .prog-tab:focus-visible {{ outline: 2px solid var(--blue); outline-offset: 1px; }}
    .prog-tab.on {{ background: var(--seg-on); color: var(--seg-on-fg); }}
    .prog-tab.on .pt-ico {{ opacity: 1; }}
    .prog-tab.on b {{ color: var(--seg-on-fg); }}
    .prog-tab.on .tc {{ color: var(--seg-on-fg); opacity: .5; }}
    .prog-tab.on.is-today::after {{ background: var(--seg-on-fg); opacity: .8; }}
    .prog-panels {{ margin-top: 12px; }}
    .prog-card {{
      position: relative; border: 1px solid var(--line); border-radius: 16px;
      background: var(--card); padding: 14px 14px 13px; box-shadow: none;
    }}
    .prog-card::before {{
      content: ""; position: absolute; left: 14px; top: -1px; width: 30px; height: 2px;
      border-radius: 0 0 2px 2px; background: var(--dc);
    }}
    .prog-card[hidden] {{ display: none !important; }}
    .prog-card:focus-visible {{ outline: 2px solid var(--dc); outline-offset: 2px; }}
    .pc-top {{ display: flex; align-items: center; flex-wrap: wrap; font-size: 10.5px; line-height: 1.5; }}
    .pc-day, .pc-fmt, .pc-slot {{ border: 0; background: none; border-radius: 0; padding: 0; font-weight: 700; letter-spacing: -.01em; white-space: nowrap; }}
    .pc-day {{ color: var(--ink); font-weight: 800; }}
    .pc-day::before {{ content: ""; display: inline-block; width: 5px; height: 5px; border-radius: 50%; background: var(--dc); margin-right: 6px; vertical-align: 1px; }}
    .pc-fmt {{ color: var(--ink-3); }}
    .pc-slot {{ color: var(--ink-3); font-variant-numeric: tabular-nums; }}
    .pc-fmt::before, .pc-slot::before {{ content: "·"; padding: 0 7px; color: var(--ink-3); opacity: .5; font-weight: 400; }}
    .pc-title {{ margin: 8px 0 0; font-size: 18px; font-weight: 800; letter-spacing: -.04em; line-height: 1.3; color: var(--ink); }}
    .pc-tag {{ margin: 5px 0 0; font-size: 12px; line-height: 1.7; color: var(--ink-2); }}
    .pc-cast {{ display: grid; grid-template-columns: 1fr; gap: 0; margin-top: 12px; border-top: 1px solid var(--line); }}
    .pc-person {{ display: flex; gap: 10px; align-items: flex-start; background: none; border: 0; border-radius: 0; padding: 10px 0 0; }}
    .pc-person + .pc-person {{ margin-top: 9px; padding-top: 11px; border-top: 1px solid var(--line); }}
    .pc-av {{
      flex: 0 0 auto; display: grid; place-items: center; width: 32px; height: 32px; border-radius: 50%;
      background: var(--card-soft); color: var(--ink-2); font-size: 12px; font-weight: 800; line-height: 1;
      overflow: hidden; box-shadow: inset 0 0 0 1px var(--line);
    }}
    .pc-av img {{ width: 100%; height: 100%; display: block; object-fit: cover; }}
    .pc-body {{ min-width: 0; flex: 1 1 auto; }}
    .pc-nm {{ margin: 0; display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }}
    .pc-nm b {{ font-size: 13px; font-weight: 800; letter-spacing: -.02em; color: var(--ink); }}
    .pc-role {{ font-size: 10.5px; font-weight: 600; color: var(--ink-3); }}
    .pc-voice {{ margin-left: auto; display: inline-flex; align-items: center; gap: 3px; font-size: 9px; font-weight: 600; color: var(--ink-3); }}
    .pc-voice .ico {{ width: 11px; height: 11px; }}
    .pc-voice code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 8.5px; background: none; border: 0; padding: 0; color: var(--ink-3); }}
    .pc-tone {{ margin: 3px 0 0; font-size: 11px; line-height: 1.6; color: var(--ink-3); }}
    .pc-catch {{ margin: 5px 0 0; font-size: 12px; line-height: 1.6; font-weight: 600; color: var(--ink-2); letter-spacing: -.01em; }}
    .pc-feat {{ list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 5px; }}
    .pc-feat li {{ position: relative; padding-left: 13px; font-size: 11.5px; line-height: 1.65; color: var(--ink-3); }}
    .pc-feat li::before {{ content: ""; position: absolute; left: 0; top: .78em; width: 6px; height: 1px; background: var(--ink-3); opacity: .45; }}
    .pc-end {{
      display: flex; gap: 9px; align-items: flex-start; margin-top: 12px;
      background: var(--card-soft); border: 0; border-radius: 12px; padding: 10px 12px;
    }}
    .pc-end-ic {{ flex: 0 0 auto; line-height: 1; color: var(--ink-3); padding-top: 1px; }}
    .pc-end-ic .ico {{ width: 15px; height: 15px; }}
    .pc-end p {{ margin: 0; font-size: 11.5px; line-height: 1.6; color: var(--ink-2); min-width: 0; }}
    .pc-end b {{ display: block; font-size: 11.5px; font-weight: 800; color: var(--ink); letter-spacing: -.01em; }}
    .prog-note {{ margin: 9px 2px 0; font-size: 10px; line-height: 1.6; color: var(--ink-3); }}
    .prog-note code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 9.5px; background: var(--card-soft); border: 1px solid var(--line); border-radius: 5px; padding: 1px 4px; }}
    .prog-arch-note {{ margin: 7px 2px 0; font-size: 10.5px; line-height: 1.6; color: var(--ink-3); display: flex; gap: 5px; align-items: flex-start; }}
    .prog-arch-note .ico {{ width: 13px; height: 13px; margin-top: 2px; }}
    .prog-arch-note b {{ color: var(--ink-2); }}
    /* 요일 카드 안 「구버전 보관함 보기」 — 조용한 테두리 버튼 */
    .pc-arch-link {{
      margin-top: 9px; display: inline-flex; align-items: center; gap: 5px; cursor: pointer; font-family: inherit;
      font-size: 11px; font-weight: 700; letter-spacing: -.01em; color: var(--ink-2);
      background: var(--card); border: 1px solid var(--line-2); border-radius: 9px; padding: 6px 10px;
      -webkit-tap-highlight-color: transparent;
    }}
    .pc-arch-link .ico {{ width: 13px; height: 13px; color: var(--ink-3); }}
    .pc-arch-link b {{ color: var(--ink); font-weight: 800; }}
    .pc-arch-link:hover {{ color: var(--ink); border-color: var(--ink-3); background: var(--card-soft); }}
    .pc-arch-link:focus-visible {{ outline: 2px solid var(--blue); outline-offset: 2px; }}

    /* ② 수치 암기송 — 음원 앱 모양 */
    .song-h {{ margin: 0; font-size: 14px; font-weight: 900; letter-spacing: -.025em; color: var(--ink); display: flex; align-items: center; gap: 6px; }}
    .song-h-n {{
      font-size: 9.5px; font-weight: 900; color: var(--ink-2); background: var(--card-soft);
      border: 1px solid var(--line-2); border-radius: 999px; padding: 1px 7px;
    }}
    .song-sub {{ margin: 5px 0 0; font-size: 11.5px; line-height: 1.6; color: var(--ink-3); }}

    .sa {{
      margin-top: 9px; padding: 11px 11px 10px; border-radius: 16px;
      background: linear-gradient(160deg, #1B1F29 0%, #262C3A 58%, #1E2431 100%);
      border: 1px solid #2E3543;
      box-shadow: 0 14px 30px -20px rgba(15, 23, 42, .65), inset 0 1px 0 rgba(255, 255, 255, .06);
      color: #fff;
    }}
    .sa[hidden] {{ display: none !important; }}
    .sa-main {{ display: flex; gap: 11px; align-items: center; }}
    .sa-art {{
      flex: 0 0 auto; width: 84px; height: 84px; border-radius: 13px;
      background-color: #333A48; background-size: cover; background-position: center;
      box-shadow: 0 10px 22px -12px rgba(0, 0, 0, .8), inset 0 0 0 1px rgba(255, 255, 255, .08);
      position: relative; overflow: hidden;
    }}
    .sa-art::after {{
      content: ""; position: absolute; inset: 0;
      background: linear-gradient(160deg, rgba(255,255,255,.16), rgba(0,0,0,.18));
    }}
    .sa-art.is-preview::before {{
      content: "준비 중"; position: absolute; z-index: 2; left: 6px; bottom: 6px;
      font-size: 8.5px; font-weight: 900; letter-spacing: -.01em; color: #2A1A05;
      background: #F4B45C; border-radius: 5px; padding: 1px 5px;
    }}
    .sa-meta {{ min-width: 0; flex: 1 1 auto; }}
    .sa-title {{
      margin: 0; font-size: 14px; font-weight: 900; letter-spacing: -.03em; line-height: 1.35; color: #fff;
      display: flex; align-items: center; gap: 7px;
    }}
    /* 가수 프로필 — 이름 옆 원형 아바타 */
    .sa-who {{ display: flex; align-items: center; gap: 8px; margin: 5px 0 0; min-width: 0; }}
    .sa-who-av {{
      flex: 0 0 auto; width: 34px; height: 34px; border-radius: 50%; overflow: hidden;
      background-color: #333A48; background-size: cover; background-position: center;
      box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .18);
    }}
    .sa-who-tx {{ min-width: 0; }}
    .sa-artist {{ margin: 0; font-size: 11.5px; font-weight: 800; color: #E8ECF5; line-height: 1.3; }}
    .sa-artist-sub {{ margin: 2px 0 0; font-size: 9.5px; color: #9FA8BA; }}
    .sa-chips {{ margin: 5px 0 0; display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }}
    .si-g, .si-len {{ font-size: 9.5px; font-weight: 800; border-radius: 999px; padding: 1px 7px; white-space: nowrap; }}
    .si-g {{ color: #7C2D12; background: #FDF2E4; border: 1px solid #F0D9BD; }}
    .si-len {{ color: var(--ink-3); background: var(--card-soft); border: 1px solid var(--line-2); }}
    .sa-chips .si-g {{ color: #FBE0BC; background: rgba(244, 180, 92, .16); border-color: rgba(244, 180, 92, .38); }}
    .sa-chips .si-len {{ color: #C6CEDD; background: rgba(255, 255, 255, .09); border-color: rgba(255, 255, 255, .16); }}

    .sa-seek {{ display: flex; align-items: center; gap: 7px; margin-top: 9px; }}
    .sa-seek input[type="range"] {{
      flex: 1 1 auto; min-width: 0; height: 20px; margin: 0;
      accent-color: #F4B45C; background: transparent; cursor: pointer;
    }}
    .sa-seek input[type="range"]:focus-visible {{ outline: 2px solid #F4B45C; outline-offset: 3px; border-radius: 6px; }}
    .sa-time {{ font-size: 9.5px; font-weight: 700; color: #9FA8BA; font-variant-numeric: tabular-nums; min-width: 26px; text-align: center; }}

    .sa-ctrl {{ display: flex; align-items: center; gap: 6px; margin-top: 5px; flex-wrap: wrap; }}
    .sa-ic {{
      width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center;
      font-family: inherit; font-size: 13px; line-height: 1; cursor: pointer;
      background: rgba(255, 255, 255, .08); color: #fff; border: 1px solid rgba(255, 255, 255, .16);
      -webkit-tap-highlight-color: transparent;
    }}
    .sa-ic:hover {{ background: rgba(255, 255, 255, .16); }}
    .sa-ic:focus-visible {{ outline: 2px solid #F4B45C; outline-offset: 2px; }}
    .sa-ic.sa-play {{ width: 42px; height: 42px; font-size: 15px; background: #F4B45C; color: #22180A; border-color: #F4B45C; }}
    .sa-ic.sa-play:hover {{ filter: brightness(1.06); background: #F4B45C; }}
    .sa-ic[aria-pressed="true"] {{ background: rgba(244, 180, 92, .22); border-color: #F4B45C; color: #F7D9A8; }}
    .sa-all {{
      margin-left: auto; font-family: inherit; cursor: pointer; font-size: 10.5px; font-weight: 900; letter-spacing: -.02em;
      color: #F4B45C; background: transparent; border: 1px solid rgba(244, 180, 92, .45);
      border-radius: 999px; padding: 5px 10px;
    }}
    .sa-all:hover {{ background: rgba(244, 180, 92, .14); }}
    .sa.is-preview .sa-ic, .sa.is-preview .sa-all {{ opacity: .45; }}
    .sa.is-preview .sa-seek input[type="range"] {{ opacity: .5; }}

    .sa-lyr {{
      position: relative; margin-top: 9px; padding-top: 7px;
      border-top: 1px solid rgba(255, 255, 255, .1);
      max-height: 168px; overflow-y: auto; scroll-behavior: smooth;
      -webkit-mask-image: linear-gradient(180deg, transparent 0, #000 10%, #000 90%, transparent 100%);
      mask-image: linear-gradient(180deg, transparent 0, #000 10%, #000 90%, transparent 100%);
    }}
    .sa-lyr-line {{
      margin: 0; padding: 4px 2px; font-size: 12px; line-height: 1.55; font-weight: 700;
      color: #8F99AC; cursor: pointer; transition: color .18s, transform .18s;
      word-break: keep-all;
    }}
    .sa-lyr-line:hover {{ color: #C6CEDD; }}
    .sa-lyr-line.on {{ color: #FFFFFF; transform: scale(1.015); transform-origin: left center; }}
    .sa-lyr-empty {{ margin: 0; padding: 6px 2px; font-size: 11px; line-height: 1.6; color: #8F99AC; }}
    .sa-lyr-hint {{ margin: 7px 0 0; font-size: 9.5px; color: #7F8899; }}

    .song-list {{ list-style: none; margin: 9px 0 0; padding: 0; display: grid; gap: 6px; }}
    .song-list[hidden] {{ display: none !important; }}
    .song-item {{ border: 1px solid var(--line); border-radius: 12px; background: var(--card); padding: 7px 8px; cursor: pointer; }}
    .song-item:hover {{ border-color: var(--line-2); background: var(--card-soft); }}
    .song-item.is-on {{ border-color: #B45309; box-shadow: inset 0 0 0 1px #B45309; background: #FFFAF1; }}
    .si-top {{ display: flex; align-items: center; gap: 8px; }}
    .si-art {{
      flex: 0 0 auto; width: 46px; height: 46px; border-radius: 9px;
      background-color: #E7E2D6; background-size: cover; background-position: center;
      box-shadow: 0 3px 8px -4px rgba(15, 23, 42, .4), inset 0 0 0 1px rgba(15, 23, 42, .06);
    }}
    .si-txt {{ min-width: 0; flex: 1 1 auto; }}
    .si-t {{ margin: 0; font-size: 12px; font-weight: 900; letter-spacing: -.02em; color: var(--ink); line-height: 1.35; }}
    .si-a {{ margin: 3px 0 0; display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }}
    .si-who-av {{
      flex: 0 0 auto; width: 20px; height: 20px; border-radius: 50%; overflow: hidden; order: -1;
      background-color: #E7E2D6; background-size: cover; background-position: center;
      box-shadow: inset 0 0 0 1px rgba(15, 23, 42, .08);
    }}
    .si-who {{ font-size: 11px; font-weight: 900; color: var(--ink); letter-spacing: -.02em; }}
    .si-m {{ margin: 3px 0 0; font-size: 10.5px; line-height: 1.5; color: var(--ink-3); }}
    .si-play {{
      flex: 0 0 auto; width: 32px; height: 32px; border-radius: 50%; cursor: pointer;
      display: grid; place-items: center; font-family: inherit; font-size: 12px; line-height: 1;
      background: #B45309; color: #fff; border: none;
    }}
    .si-play:hover {{ filter: brightness(1.08); }}
    .si-dl {{ flex: 0 0 auto; font-size: 10.5px; font-weight: 800; color: var(--ink-2); text-decoration: none; border: 1px solid var(--line-2); border-radius: 999px; padding: 3px 8px; }}
    .si-dl:hover {{ color: var(--blue-d); border-color: var(--blue-l2); background: var(--blue-l); }}
    .si-lyr {{ margin-top: 6px; border-top: 1px dashed var(--line-2); padding-top: 5px; }}
    .si-lyr summary {{ cursor: pointer; font-size: 10.5px; font-weight: 800; color: var(--ink-3); list-style: none; }}
    .si-lyr summary::-webkit-details-marker {{ display: none; }}
    .si-lyr summary::before {{ content: "▸ "; }}
    .si-lyr[open] summary::before {{ content: "▾ "; }}
    .si-lyr p {{ margin: 5px 0 0; font-size: 11.5px; line-height: 1.75; color: var(--ink-2); white-space: pre-line; }}

    .song-empty {{
      margin-top: 9px; padding: 13px 13px 12px; border: 1px dashed var(--line-2); border-radius: 13px;
      background: var(--card-soft); text-align: left;
    }}
    .se-t {{ margin: 0; font-size: 12.5px; font-weight: 900; letter-spacing: -.02em; color: var(--ink); }}
    .se-d {{ margin: 5px 0 0; font-size: 11.5px; line-height: 1.65; color: var(--ink-2); }}
    .se-spec {{ list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 4px; font-size: 10.5px; line-height: 1.6; color: var(--ink-3); }}
    .se-spec li {{ position: relative; padding-left: 11px; }}
    .se-spec li::before {{ content: ""; position: absolute; left: 0; top: .6em; width: 4px; height: 4px; border-radius: 50%; background: #B45309; }}
    .song-spec {{ margin: 7px 2px 0; font-size: 10px; line-height: 1.6; color: var(--ink-3); }}
    .song-spec code, .se-spec code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 9.5px; background: var(--card-soft); border: 1px solid var(--line-2); border-radius: 5px; padding: 1px 4px; }}

    /* ③ 듣기 화면 — 「다음 방송」 카드 · 구버전 보관함 (2026-12-16 3차) */
    .ln-home {{ max-width: 720px; margin: 14px auto 0; padding: 0 14px; display: grid; gap: 10px; }}
    .nx-card {{
      position: relative; overflow: hidden; border-radius: 18px; padding: 15px 15px 14px;
      background: linear-gradient(158deg, #141A26 0%, #202736 58%, #171E2A 100%);
      border: 1px solid #2B3444; color: #fff;
      box-shadow: 0 18px 34px -26px rgba(15, 23, 42, .75);
    }}
    .nx-top {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .nx-k {{ font-size: 9px; font-weight: 800; letter-spacing: .16em; color: #F4B45C; }}
    .nx-t {{ display: inline-flex; align-items: center; gap: 5px; font-size: 10.5px; font-weight: 700; color: #A9B8CC; font-variant-numeric: tabular-nums; }}
    .nx-t .ico {{ width: 12px; height: 12px; }}
    .nx-title {{ margin: 9px 0 0; font-size: 18px; font-weight: 800; letter-spacing: -.04em; line-height: 1.32; color: #fff; }}
    .nx-title .nx-n {{ color: #F4B45C; }}
    .nx-meta {{ margin: 6px 0 0; font-size: 11.5px; line-height: 1.6; color: #C6CEDD; }}
    .nx-meta b {{ color: #fff; font-weight: 800; }}
    .nx-note {{ margin: 9px 0 0; font-size: 11px; line-height: 1.65; color: #8FA0B8; }}
    /* 구버전 보관함 — 2026-12-16(4차): 새 회차가 비었다고 화면 한가운데서 펼쳐 서지 않는다.
       늘 접힌 채, 페이지 맨 아래 구석의 작고 조용한 바(점선 테두리 · 작은 글씨 · 낮은 대비)로만 남는다. */
    .ep-arch {{ max-width: 720px; margin: 16px auto 28px; padding: 0 14px; }}
    .ep-arch.is-quiet {{ width: fit-content; max-width: min(420px, calc(100% - 76px)); margin: 16px 62px 22px auto; padding: 0; }}
    .ep-arch.is-quiet .ea-box {{ background: transparent; border: 1px dashed var(--line-2); border-radius: 10px; }}
    .ep-arch.is-quiet .ea-box > summary {{ padding: 7px 10px; gap: 6px; }}
    .ep-arch.is-quiet .ea-box > summary:hover {{ background: var(--card-soft); border-radius: 10px; }}
    .ep-arch.is-quiet .ea-ic .ico {{ width: 12px; height: 12px; }}
    .ep-arch.is-quiet .ea-lb {{ font-size: 10.5px; font-weight: 700; color: var(--ink-3); }}
    .ep-arch.is-quiet .ea-n {{ font-size: 9.5px; font-weight: 600; color: var(--ink-3); }}
    .ep-arch.is-quiet .ea-hint {{ font-size: 9.5px; }}
    .ep-arch.is-quiet .ea-caret .ico {{ width: 11px; height: 11px; }}
    .ep-arch.is-quiet .ea-desc {{ padding: 8px 10px 0; font-size: 10.5px; }}
    .ep-arch.is-quiet .ea-list {{ padding: 2px 10px 9px; }}
    /* 눌러 펼친 동안에만 넓어진다(그때만 2열=넓은 화면 / 1열=좁은 화면) */
    .ep-arch.is-quiet.is-open {{ width: auto; max-width: min(720px, calc(100% - 28px)); margin-left: auto; margin-right: 26px; }}
    /* 새 편성 회차가 아직 없을 때 — 빈 화면 가운데에 검색 줄·보관함만 떠 있지 않게,
       검색 줄과 보관함 바를 함께 화면 맨 아래로 내린다. 밀어 내리는 높이는 페이지 스크립트가 잰다. */
    .ep-arch-push {{ flex: none; width: 100%; pointer-events: none; }}
    .ea-box {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; box-shadow: none; }}
    .ea-box > summary {{
      list-style: none; cursor: pointer; display: flex; align-items: center; gap: 8px;
      padding: 13px 14px; font-family: inherit; -webkit-tap-highlight-color: transparent;
    }}
    .ea-box > summary::-webkit-details-marker {{ display: none; }}
    .ea-box > summary:hover {{ background: var(--card-soft); }}
    .ea-box > summary:focus-visible {{ outline: 2px solid var(--blue); outline-offset: -3px; border-radius: 15px; }}
    .ea-ic {{ flex: 0 0 auto; line-height: 1; color: var(--ink-3); }}
    .ea-ic .ico {{ width: 15px; height: 15px; }}
    .ea-lb {{ flex: 0 0 auto; font-size: 13.5px; font-weight: 800; letter-spacing: -.02em; color: var(--ink); }}
    .ea-n {{ flex: 0 0 auto; font-size: 11px; font-weight: 700; color: var(--ink-3); letter-spacing: -.01em; white-space: nowrap; }}
    .ea-hint {{ display: none; margin-left: auto; font-size: 10px; font-weight: 600; color: var(--ink-3); white-space: nowrap; }}
    .ea-caret {{ flex: 0 0 auto; margin-left: auto; color: var(--ink-3); transition: transform .16s; line-height: 1; }}
    .ea-caret .ico {{ width: 15px; height: 15px; }}
    .ea-box[open] .ea-caret {{ transform: rotate(180deg); }}
    .ea-box[open] > summary {{ border-bottom: 1px solid var(--line); }}
    .ea-desc {{ margin: 0; padding: 10px 14px 0; font-size: 11px; line-height: 1.65; color: var(--ink-3); }}
    .ea-list {{ display: grid; grid-template-columns: 1fr; padding: 2px 14px 10px; }}
    /* 회차 버튼(.ep-tab)의 기본 알약 모양·색을 보관함 안에서만 눌러 둔다.
       radio.html 의 #radio-views-css 가 이 블록 뒤에 오므로 선택자를 한 단계 더 좁힌다. */
    .ea-box .ea-list .ep-tab,
    .ea-box .ea-list .ep-tab:hover,
    .ea-box .ea-list .ep-tab:active,
    .ea-box .ea-list .ep-tab.on {{
      position: relative; flex: none; min-width: 0; width: 100%; display: flex; flex-direction: row;
      align-items: center; justify-content: flex-start; gap: 9px; text-align: left;
      border: 0; border-radius: 0;
      box-shadow: none; padding: 10px 6px; transform: none;
    }}
    /* 줄 구분선은 국경선(border) 대신 머리카락 선 한 개로 — fx.css 의 .ep-tab.on !important 테두리와 부딪히지 않게 */
    .ea-box .ea-list .ep-tab::before {{
      content: ""; position: absolute; left: 0; right: 0; top: 0; height: 1px; background: var(--line);
    }}
    .ea-box .ea-list .ep-tab {{ background: transparent; color: var(--ink-2); }}
    .ea-box .ea-list .ep-tab:hover {{ background: var(--card-soft); color: var(--ink); }}
    .ea-box .ea-list .ep-tab.on {{ background: var(--card-soft); color: var(--ink); }}
    .ea-box .ea-list .ep-tab b {{ flex: 0 0 auto; font-size: 10px; font-weight: 800; color: var(--ink-3); letter-spacing: -.01em; min-width: 28px; }}
    .ea-box .ea-list .ep-tab .d {{ flex: 0 0 auto; font-size: 11.5px; font-weight: 700; color: var(--ink-3); font-variant-numeric: tabular-nums; }}
    .ea-box .ea-list .ep-tab .ea-t {{
      min-width: 0; flex: 1 1 auto; font-size: 11.5px; font-weight: 600; line-height: 1.45;
      color: var(--ink-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }}
    .ea-box .ea-list .ep-tab:hover b, .ea-box .ea-list .ep-tab:hover .d {{ color: var(--ink-2); }}
    .ea-box .ea-list .ep-tab:hover .ea-t {{ color: var(--ink); }}
    .ea-box .ea-list .ep-tab.on b {{ color: var(--blue-d); }}
    .ea-box .ea-list .ep-tab.on .d {{ color: var(--ink-2); }}
    .ea-box .ea-list .ep-tab.on .ea-t {{ color: var(--ink); font-weight: 700; }}
    /* 구버전 회차를 보는 동안 메인 회차 목록 줄의 지금 회차 칸이 빌 때 */
    .rt-toggle .rt-now:empty::after {{ content: "구버전 회차 보는 중"; color: var(--ink-2); }}

        @media (min-width: 560px) {{
      .pc-cast {{ grid-template-columns: 1fr 1fr; column-gap: 22px; }}
      .pc-cast > .pc-person:only-child {{ grid-column: 1 / -1; }}
      .pc-person + .pc-person {{ margin-top: 0; padding-top: 10px; border-top: 0; }}
      .pc-title {{ font-size: 19px; }}
      .ea-list {{ grid-template-columns: 1fr 1fr; column-gap: 22px; }}
      .ea-hint {{ display: inline; }}
      .ea-caret {{ margin-left: 0; }}
      .sa-art {{ width: 104px; height: 104px; }}
      .sa-title {{ font-size: 15.5px; }}
    }}
    @media (min-width: 760px) {{
      .prog-bar {{ max-width: calc(100% - 24px); padding: 0 16px; }}
      .prog {{ padding: 14px 16px 15px; }}
      .prog-h, .song-h {{ font-size: 15px; }}
      .prog-tab {{ gap: 4px; padding: 10px 4px 9px; }}
      .prog-tab .pt-ico {{ width: 18px; height: 18px; }}
      .prog-tab b {{ font-size: 14px; }}
      .prog-tab .tc {{ font-size: 8.5px; }}
      .prog-tab.is-today::after {{ bottom: 5px; }}
      .pc-tag {{ font-size: 12.5px; }}
      .pc-cast, .pc-feat, .pc-end {{ max-width: 900px; }}
      .sa {{ max-width: 900px; padding: 13px 14px 12px; }}
      .sa-art {{ width: 116px; height: 116px; border-radius: 15px; }}
      .sa-lyr {{ max-height: 210px; }}
      .sa-lyr-line {{ font-size: 12.5px; }}
      .song-list, .song-empty, .song-spec {{ max-width: 900px; }}
      .ep-arch {{ max-width: calc(100% - 24px); padding: 0 16px; }}
      .ln-home {{ max-width: calc(100% - 24px); padding: 0 16px; }}
      .ea-lb {{ font-size: 14.5px; }}
      .ea-t {{ font-size: 12px; }}
      .nx-title {{ font-size: 19px; }}
      .nx-note {{ font-size: 11.5px; }}
    }}
    @media (min-width: 1120px) {{
      .prog-bar {{ max-width: calc(100% - 32px); padding: 0 20px; }}
      .ep-arch {{ max-width: calc(100% - 32px); padding: 0 20px; }}
      .prog-tab {{ flex-direction: row; justify-content: flex-start; gap: 7px; padding: 12px 10px; }}
      .prog-tab .pt-ico {{ width: 17px; height: 17px; }}
      .prog-tab b {{ font-size: 13.5px; }}
      .prog-tab .tc {{ display: none; }}
      .prog-tab .tl {{
        display: inline-block; min-width: 0; max-width: 100%;
        font-size: 10px; font-weight: 700; letter-spacing: -.01em; color: var(--ink-3);
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      }}
      .prog-tab .tl::before {{ content: "·"; padding-right: 6px; color: var(--ink-3); opacity: .5; font-weight: 400; }}
      .prog-tab.on .tl {{ color: var(--seg-on-fg); opacity: .72; }}
      .prog-tab.on .tl::before {{ color: var(--seg-on-fg); opacity: .5; }}
      .prog-tab.is-today::after {{ left: 10px; margin-left: 0; bottom: 7px; }}
      .sa-art {{ width: 132px; height: 132px; }}
      .sa-title {{ font-size: 17px; }}
      .sa-lyr {{ max-height: 240px; }}
    }}
{CSS_END}"""


def build_prog_view(data: dict) -> str:
    progs = data["programs"]
    end = data["endingCorner"]
    default_day = data.get("todayHint", "wed")
    if not any(p["day"] == default_day for p in progs):
        default_day = progs[0]["day"]
    default_prog = next(p for p in progs if p["day"] == default_day)

    tabs, panels = [], []
    for p in progs:
        on = p["day"] == default_day
        tabs.append(
            f'<button type="button" class="prog-tab{" on" if on else ""}{" is-today" if on else ""}"'
            f' role="tab" id="prog-tab-{p["day"]}" aria-controls="prog-{p["day"]}"'
            f' aria-selected="{"true" if on else "false"}" tabindex="{0 if on else -1}"'
            f' data-day="{p["day"]}" style="--dc:{p["color"]}"'
            f' title="{esc(p["weekday"])} · {esc(p["title"])} · {esc(" · ".join(c["name"] for c in p["cast"]))}">'
            + ico(DAY_ICONS.get(p["day"], "signal"), "pt-ico")
            + f'<b>{p["short"]}</b>'
            f'<span class="tc" aria-hidden="true">{p["day"].upper()}</span>'
            f'<span class="tl" aria-hidden="true">{esc(p["tabLabel"])}</span>'
            '</button>'
        )
        cast = "".join(
            '<div class="pc-person">'
            '<span class="pc-av" aria-hidden="true">'
            + (f'<img src="{esc(c["avatar"])}" alt="" loading="lazy">' if c.get("avatar") else esc(c["name"][0]))
            + '</span>'
            '<div class="pc-body">'
            f'<p class="pc-nm"><b>{esc(c["name"])}</b><span class="pc-role">{esc(c["role"])}</span>'
            f'<span class="pc-voice" title="목소리 키">' + ico("mic") + f'<code>{esc(c["voice"])}</code></span></p>'
            f'<p class="pc-tone">{esc(c["tone"])}</p>'
            f'<p class="pc-catch">“{esc(c["catch"])}”</p>'
            '</div></div>'
            for c in p["cast"]
        )
        feats = "".join(f"<li>{esc(f)}</li>" for f in p["features"])
        panels.append(
            f'<article class="prog-card" role="tabpanel" id="prog-{p["day"]}"'
            f' aria-labelledby="prog-tab-{p["day"]}" data-day="{p["day"]}"'
            f' style="--dc:{p["color"]}" tabindex="0"{" hidden" if not on else ""}>'
            '<div class="pc-top">'
            f'<span class="pc-day">{esc(p["weekday"])}</span>'
            f'<span class="pc-fmt">{esc(p["format"])}</span>'
            f'<span class="pc-slot">{esc(p["slot"])}</span>'
            '</div>'
            f'<h3 class="pc-title">{esc(p["title"])}</h3>'
            f'<p class="pc-tag">{esc(p["tagline"])}</p>'
            f'<div class="pc-cast">{cast}</div>'
            f'<div class="pc-eps" data-eps-for="{p["day"]}" data-weekday="{esc(p["weekday"])}"></div>'
            f'<ul class="pc-feat">{feats}</ul>'
            '<div class="pc-end">'
            '<span class="pc-end-ic" aria-hidden="true">' + ico("note") + '</span>'
            f'<p><b>{esc(end["badge"])} · 「{esc(end["name"])}」</b>{esc(p["ending"])}</p>'
            '</div>'
            '</article>'
        )

    return "\n".join([
        build_symbols(),
        '  <div class="rview" id="view-prog" role="tabpanel" aria-labelledby="rtab-prog" hidden>',
        '  <div class="prog-bar">',
        '    <div class="prog" id="progSched">',
        '      <div class="prog-head">',
        '        <div class="prog-title-row">',
        '          <h2 class="prog-h" id="progTitle">' + ico("calendar") + ' 요일별 편성표</h2>',
        f'          <span class="prog-today" id="progToday">오늘은 {esc(default_prog["weekday"])} · {esc(default_prog["title"])}</span>',
        '        </div>',
        '        <p class="prog-sub">요일마다 방송도 진행자도 다릅니다. 요일을 고르면 그 요일 방송과 그 요일에 나간 회차(날짜)가 서고, 날짜를 누르면 바로 그 회차가 재생됩니다. 2026-12-17 새 편성부터 보여 줍니다.</p>',
        '      </div>',
        '      <div class="prog-tabs" role="tablist" aria-label="요일별 라디오 편성">',
        "\n".join("        " + t for t in tabs),
        '      </div>',
        '      <div class="prog-panels">',
        "\n".join("        " + p for p in panels),
        '      </div>',
        '      <p class="prog-note">같은 목소리 키는 음색도 같습니다 — 한 회차에 두 역할을 함께 세우지 않습니다. 이름·직함·목소리 키·프로필 정본은 <code>data/radio/programs.json</code>.',
        '      <p class="prog-arch-note">' + ico("archive") + '<span><b>구버전 보관함</b> — 2026-12-17 새 요일별 편성 이전의 회차는 이 편성표에서 빼고, <b>라디오 듣기</b> 화면의 「구버전 보관함」에 모아 두었습니다.</span></p>',
        '    </div>',
        '  </div>',
        '  </div>',
    ])


def build_song_view(songs: dict) -> str:
    start = songs.get("startsAt", "2026-12-17")
    return "\n".join([
        '  <div class="rview" id="view-song" role="tabpanel" aria-labelledby="rtab-song" hidden>',
        '  <div class="prog-bar">',
        '    <div class="prog" id="songSched">',
        '      <h2 class="song-h"><span aria-hidden="true">🎵</span> 수치 암기송 모음 <span class="song-h-n" id="songCount2">0곡</span></h2>',
        '      <p class="song-sub">매일 아침 라디오 마지막 코너 「오늘의 수치 암기송」을 노래만 따로 모은 목록입니다. 회차마다 가수(예명)와 장르가 달라지고, 본편에서는 진행자가 그 가수를 소개한 뒤 노래가 나갑니다 — 여기에는 소개 멘트 없이 노래만 담았습니다.</p>',
        '',
        '      <div class="sa is-preview" id="saPlayer">',
        '        <div class="sa-main">',
        '          <div class="sa-art is-preview" id="saArt" role="img" aria-label="앨범 자켓"></div>',
        '          <div class="sa-meta">',
        '            <p class="sa-title" id="saTitle">첫 암기송을 준비 중입니다</p>',
        '            <div class="sa-who">',
        '              <span class="sa-who-av" id="saArtistAv" role="img" aria-label="가수 프로필"></span>',
        '              <span class="sa-who-tx">',
        '                <p class="sa-artist" id="saArtist">아직 가수 없음</p>',
        f'                <p class="sa-artist-sub" id="saArtistSub">{esc(start)}(목) 06:00 · 라디오 19편 마지막</p>',
        '              </span>',
        '            </div>',
        '            <p class="sa-chips" id="saChips"><span class="si-g" id="saGenre">장르 미정</span><span class="si-len" id="saLen">0:00</span></p>',
        '          </div>',
        '        </div>',
        '        <div class="sa-seek">',
        '          <span class="sa-time" id="saCur">0:00</span>',
        '          <input type="range" id="saSeek" min="0" max="1000" value="0" step="1" aria-label="재생 위치" disabled>',
        '          <span class="sa-time" id="saDur">0:00</span>',
        '        </div>',
        '        <div class="sa-ctrl">',
        '          <button type="button" class="sa-ic" data-sp="prev" aria-label="이전 곡">⏮</button>',
        '          <button type="button" class="sa-ic sa-play" data-sp="play" id="spPlay" aria-label="재생">▶︎</button>',
        '          <button type="button" class="sa-ic" data-sp="next" aria-label="다음 곡">⏭</button>',
        '          <button type="button" class="sa-ic" data-sp="repeat" id="spRepeat" aria-pressed="false" aria-label="반복 재생">🔁</button>',
        '          <button type="button" class="sa-all" data-sp="playall">▶︎ 전체 연속 재생</button>',
        '        </div>',
        '        <div class="sa-lyr" id="saLyrics" aria-label="가사">',
        f'          <p class="sa-lyr-empty" id="saLyrEmpty">내일 {esc(start)}(목) 첫 곡부터 이 자리에서 가사가 흐르고, 지금 부르는 줄이 밝아집니다.</p>',
        '        </div>',
        '        <audio id="songAudio" preload="metadata"></audio>',
        '      </div>',
        '',
        '      <ul class="song-list" id="songList" hidden></ul>',
        '      <div class="song-empty" id="songEmpty">',
        '        <p class="se-t">첫 암기송은 ' + esc(start) + ' (목) 아침에 나옵니다</p>',
        '        <p class="se-d">그날부터 매일 한 곡씩 이 화면에 앨범으로 쌓입니다. 방송 마지막 코너를 그대로 따로 저장한 파일이라, 이동 중에는 암기송만 이어 들을 수 있습니다.</p>',
        '        <ul class="se-spec">',
        '          <li>회차마다 가수(예명)·보컬·장르가 달라집니다 — 요일에 고정된 가수는 없습니다.</li>',
        '          <li>한 곡 40~70초 — 그날 외우기 어려운 핵심 수치 2~4개만 담습니다.</li>',
        '          <li>가사는 방송 표기 그대로, 숫자와 단위까지 노래로 부릅니다.</li>',
        '          <li>파일 <code>audio/songs/YYYY-MM-DD.mp3</code> · 목록 <code>data/radio/songs.json</code></li>',
        '        </ul>',
        '      </div>',
        '      <p class="song-spec">🎧 곡이 쌓이면 이 목록이 자동으로 채워집니다 — 페이지를 고칠 필요 없이 파일과 목록 한 줄만 늘리면 됩니다.</p>',
        '    </div>',
        '  </div>',
        '  </div>',
    ])


def build_html(data: dict, songs: dict) -> str:
    return "\n".join([
        HTML_BEGIN,
        '  <!-- 라디오 3화면 — 📅 요일별 편성표 · 🎵 수치 암기송 (정본 data/radio/programs.json · songs.json, tools/gen_programs_block.py 가 그린다) -->',
        build_prog_view(data),
        build_song_view(songs),
        HTML_END,
    ])


def splice(page: str, begin: str, end: str, body: str) -> str:
    if begin in page and end in page:
        head, rest = page.split(begin, 1)
        _, tail = rest.split(end, 1)
        return head + body + tail
    raise SystemExit(f"marker not found: {begin!r}")


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    data.setdefault("todayHint", "wed")
    songs = json.loads(SONGS.read_text(encoding="utf-8")) if SONGS.exists() else {"songs": []}
    page = PAGE.read_text(encoding="utf-8")
    new = splice(page, CSS_BEGIN, CSS_END, build_css())
    new = splice(new, HTML_BEGIN, HTML_END, build_html(data, songs))
    script = (ROOT / "tools" / "_page_script.html").read_text(encoding="utf-8")
    i = new.index(SCRIPT_HEAD)
    j = new.index("</body>", i)
    new = new[:i] + script + "</body>" + new[j + len("</body>"):]
    if "--check" in sys.argv:
        print("same" if new == page else "DIFFERENT")
        return
    PAGE.write_text(new, encoding="utf-8")
    print(f"radio.html updated · {len(new.splitlines())} lines · songs={len(songs.get('songs', []))}")


if __name__ == "__main__":
    main()
