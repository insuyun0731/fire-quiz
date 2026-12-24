#!/usr/bin/env python3
"""media-manifest.json 생성기 — 홈의 '오프라인 다운로드' 목록이 읽는다.

라디오(MP3)·지난 회차(아카이브 JSON)·예습 웹툰(날짜 폴더 이미지)을 훑어
항목별 파일 목록과 용량을 적는다. 새 회차·라디오·웹툰을 올린 뒤 한 번 돌린다.

    python3 tools/media-manifest.py

결과: media-manifest.json (저장소 루트)

예습 웹툰은 같은 날짜에 여러 편(A/B)이 올 수 있으므로 회차 폴더(ep3·ep5·ep6a …)가
있으면 편별로 항목을 따로 만든다(key: webtoon:2026-12-04-ep5). 날짜 폴더에 예전처럼
혼자 있는 폴더(panel 등)만 있으면 지금까지처럼 날짜당 항목 하나(webtoon:2026-12-02)다.
편이 둘 이상인 날짜에는 예전에 저장해 둔 webtoon:2026-12-04 기록이 목록에서
사라지지 않도록 날짜 전체 항목(구회차 호환)도 함께 남긴다.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = timezone(timedelta(hours=9))


def size_of(rel):
    try:
        return os.path.getsize(os.path.join(ROOT, rel))
    except OSError:
        return 0


def rel_files(folder, exts):
    out = []
    base = os.path.join(ROOT, folder)
    for dirpath, _dirs, files in os.walk(base):
        for name in sorted(files):
            if not name.lower().endswith(exts):
                continue
            full = os.path.join(dirpath, name)
            out.append(os.path.relpath(full, ROOT).replace(os.sep, "/"))
    return out


WEBTOON_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")
EP_DIR_RE = re.compile(r"^ep(\d+)([a-zA-Z])?$")
EP_LETTER_RE = re.compile(r"^ep([a-zA-Z])$")


def image_files(folder):
    """폴더 아래 이미지 파일 — 회차 폴더 까지 훑고, 순서를 고정한다."""
    out = []
    base = os.path.join(ROOT, folder)
    if not os.path.isdir(base):
        return out
    for dirpath, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            if not name.lower().endswith(WEBTOON_EXTS):
                continue
            full = os.path.join(dirpath, name)
            out.append(os.path.relpath(full, ROOT).replace(os.sep, "/"))
    return out


def image_files_direct(folder):
    """폴더 바로 아래(회차 폴더 밖)에 놓인 이미지 — 날짜 공통 표지 등."""
    base = os.path.join(ROOT, folder)
    if not os.path.isdir(base):
        return []
    return [
        (folder + "/" + name)
        for name in sorted(os.listdir(base))
        if name.lower().endswith(WEBTOON_EXTS) and os.path.isfile(os.path.join(base, name))
    ]


def is_episode_dir(name):
    return bool(EP_DIR_RE.match(name) or EP_LETTER_RE.match(name))


def episode_label(name):
    """ep5 → '제5화', ep6a → '제6화 A', epB → 'B편'."""
    m = EP_DIR_RE.match(name)
    if m:
        label = "제%d화" % int(m.group(1))
        if m.group(2):
            label += " " + m.group(2).upper()
        return label
    m = EP_LETTER_RE.match(name)
    if m:
        return m.group(1).upper() + "편"
    return name


def episode_sort_key(name):
    m = EP_DIR_RE.match(name)
    if m:
        return (0, int(m.group(1)), (m.group(2) or "").lower())
    m = EP_LETTER_RE.match(name)
    if m:
        return (1, 0, m.group(1).lower())
    return (2, 0, name.lower())


def pick_cover(files):
    """표지 — cover.* 가 있으면 그것, 없으면 첫 컷."""
    for f in files:
        base = os.path.basename(f).lower()
        if base.startswith("cover"):
            return f
    return files[0] if files else ""


def _cover_title(html):
    """뷰어 페이지 표지의 제목(<div class="cover-in"> 안의 h1)."""
    m = re.search(r'<div class="cover-in">(.*?)</div>', html, re.S)
    block = m.group(1) if m else html
    m = re.search(r"<h1[^>]*>(.*?)</h1>", block, re.S)
    if not m:
        return ""
    text = re.sub(r"<br\s*/?>", " ", m.group(1))
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", text).strip()


def webtoon_pages():
    """(날짜, 회차폴더) → (뷰어 페이지 파일명, 표지 제목).

    저장소의 HTML 이 images/webtoon/날짜/회차/ 를 참조하면 그 페이지를 뷰어로 본다.
    """
    out = {}
    try:
        names = sorted(os.listdir(ROOT))
    except OSError:
        return out
    for name in names:
        if not name.lower().endswith(".html"):
            continue
        try:
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                html = f.read()
        except OSError:
            continue
        title = _cover_title(html)
        for m in re.finditer(r"images/webtoon/(\d{4}-\d{2}-\d{2})/([A-Za-z0-9_-]+)/", html):
            key = (m.group(1), m.group(2))
            if key not in out:
                out[key] = (name, title)
    return out


def radio_titles():
    """radio.html 의 회차 라벨에서 편수·제목을 읽는다(없으면 날짜로 대체)."""
    titles = {}
    path = os.path.join(ROOT, "radio.html")
    try:
        html = open(path, encoding="utf-8").read()
    except OSError:
        return titles
    for m in re.finditer(r'<section\b[^>]*data-ep="(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</section>', html, re.S):
        date, body = m.groups()
        match = re.search(r'<h2\b[^>]*class="[^"]*player-title[^"]*"[^>]*>(.*?)</h2>', body, re.S)
        if not match:
            continue
        title = re.sub(r"<[^>]+>", " ", match.group(1))
        titles[date] = (None, re.sub(r"\s+", " ", title).strip())
    return titles


def build():
    items = []

    # 🎧 라디오 — audio/*.mp3
    titles = radio_titles()
    for rel in rel_files("audio", (".mp3",)):
        if os.path.dirname(rel) != "audio":
            continue
        name = os.path.basename(rel)
        m = re.match(r"(\d{4}-\d{2}-\d{2})\.mp3$", name)
        if m:
            date = m.group(1)
            ep, title = titles.get(date, (None, ""))
            title = re.sub(r"^\d+편\.\s*", "", title)
            label = "🎧 " + (("%d편 · " % ep) if ep else "") + date + ((" · " + title) if title else "")
            key = "radio:" + date
        else:
            date = ""
            label = "🎧 " + re.sub(r"\.mp3$", "", name)
            key = "radio:" + re.sub(r"\.mp3$", "", name)
        items.append({
            "key": key,
            "kind": "radio",
            "title": label,
            "date": date,
            "bytes": size_of(rel),
            "files": [rel],
        })

    # Approved song catalogue only. Never infer a radio from nested BGM/song paths.
    try:
        songs = json.load(open(os.path.join(ROOT, "data/radio/songs.json"), encoding="utf-8")).get("songs", [])
    except (OSError, ValueError):
        songs = []
    seen_song_keys = set()
    for song in songs:
        date = str(song.get("date", ""))
        rel = str(song.get("file", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not re.fullmatch(r"audio/songs/[A-Za-z0-9_.-]+\.mp3", rel):
            continue
        key = "song:" + date
        if key in seen_song_keys or not os.path.isfile(os.path.join(ROOT, rel)):
            continue
        seen_song_keys.add(key)
        items.append({"key":key,"kind":"song","title":"🎵 "+str(song.get("title") or date),"date":date,"bytes":size_of(rel),"files":[rel]})

    # 🗂 지난 회차 — archives/manifest.json 의 회차별 문제 JSON
    try:
        man = json.load(open(os.path.join(ROOT, "archives", "manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        man = {"rounds": []}
    for rnd in man.get("rounds", []):
        files = []
        for _page, info in (rnd.get("pages") or {}).items():
            f = info.get("file")
            if f and f not in files and os.path.exists(os.path.join(ROOT, f)):
                files.append(f)
        if not files:
            continue
        items.append({
            "key": "round:" + str(rnd.get("key") or rnd.get("round")),
            "kind": "round",
            "title": "🗂 " + str(rnd.get("round") or rnd.get("key")),
            "date": str(rnd.get("date") or ""),
            "bytes": sum(size_of(f) for f in files),
            "files": files,
        })

    # 🎨 예습 웹툰 — images/webtoon/YYYY-MM-DD/**
    #   회차 폴더가 있으면 편별 항목 + (편이 둘 이상이면) 날짜 전체 항목.
    #   회차 폴더가 없으면 지금까지처럼 날짜당 항목 하나.
    pages = webtoon_pages()
    webtoon_root = os.path.join(ROOT, "images", "webtoon")
    dates = []
    if os.path.isdir(webtoon_root):
        dates = sorted(
            d for d in os.listdir(webtoon_root)
            if re.match(r"^\d{4}-\d{2}-\d{2}$", d) and os.path.isdir(os.path.join(webtoon_root, d))
        )

    def webtoon_item(date, key_suffix, title, files, page="", cover=""):
        return {
            "key": "webtoon:" + date + key_suffix,
            "kind": "webtoon",
            "title": title,
            "date": date,
            "url": page,              # 뷰어 페이지(저장소 기준 상대 경로) — 없으면 빈 값
            "cover": cover,           # 표지 이미지 경로
            "bytes": sum(size_of(f) for f in files),
            "files": files,
        }

    for date in dates:
        date_dir = "images/webtoon/" + date
        all_files = image_files(date_dir)
        if not all_files:
            continue
        base = os.path.join(ROOT, date_dir)
        subs = sorted(
            (d for d in os.listdir(base)
             if os.path.isdir(os.path.join(base, d)) and is_episode_dir(d)),
            key=episode_sort_key,
        )
        root_files = image_files_direct(date_dir)

        if not subs:
            # 회차 폴더 없는 날짜 — 예전과 같은 항목 하나 (webtoon:2026-12-02)
            page, _title = pages.get((date, "panel"), ("", ""))
            if not page:
                for (d, _sub), info in sorted(pages.items()):
                    if d == date:
                        page = info[0]
                        break
            items.append(webtoon_item(
                date, "", "🎨 예습 웹툰 " + date, all_files,
                page=page, cover=pick_cover(all_files),
            ))
            continue

        for sub in subs:
            files = image_files(date_dir + "/" + sub)
            if not files:
                continue
            page, cover_title = pages.get((date, sub), ("", ""))
            title = "🎨 예습 웹툰 %s · %s" % (date, episode_label(sub))
            if cover_title:
                title += " " + cover_title
            items.append(webtoon_item(
                date, "-" + sub, title, files,
                page=page, cover=pick_cover(files),
            ))

        if len(subs) >= 2 or root_files:
            # 구회차 호환 — 예전에 저장해 둔 webtoon:YYYY-MM-DD 기록을 그대로 쓴다
            items.append(webtoon_item(
                date, "", "🎨 예습 웹툰 %s · 전체 회차" % date, all_files,
                page="", cover=pick_cover(all_files),
            ))

    out = {
        "version": 1,
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "note": "tools/media-manifest.py 가 만든다. 홈의 오프라인 다운로드 목록이 읽는다.",
        "items": items,
    }
    path = os.path.join(ROOT, "media-manifest.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    total = sum(i["bytes"] for i in items)
    print("media-manifest.json · 항목 %d개 · 합계 %.1f MB" % (len(items), total / 1048576))
    for i in items:
        print("  %-28s %8.1f MB  %3d files" % (i["key"], i["bytes"] / 1048576, len(i["files"])))


if __name__ == "__main__":
    build()
