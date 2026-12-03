#!/usr/bin/env python3
"""media-manifest.json 생성기 — 홈의 '오프라인 다운로드' 목록이 읽는다.

라디오(MP3)·지난 회차(아카이브 JSON)·예습 웹툰(날짜 폴더 이미지)을 훑어
항목별 파일 목록과 용량을 적는다. 새 회차·라디오·웹툰을 올린 뒤 한 번 돌린다.

    python3 tools/media-manifest.py

결과: media-manifest.json (저장소 루트)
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


def radio_titles():
    """radio.html 의 회차 라벨에서 편수·제목을 읽는다(없으면 날짜로 대체)."""
    titles = {}
    path = os.path.join(ROOT, "radio.html")
    try:
        html = open(path, encoding="utf-8").read()
    except OSError:
        return titles
    for m in re.finditer(
        r"(\d+)편\s*·\s*(\d{4}-\d{2}-\d{2})\s*·\s*([^<]*)</div>\s*(?:<div[^>]*>.*?</div>\s*)*<h2[^>]*>(.*?)</h2>",
        html,
        re.S,
    ):
        ep, date, _who, title = m.groups()
        title = re.sub(r"<[^>]+>", "", title)
        title = re.sub(r"\s+", " ", title).strip()
        titles[date] = (int(ep), title)
    return titles


def build():
    items = []

    # 🎧 라디오 — audio/*.mp3
    titles = radio_titles()
    for rel in rel_files("audio", (".mp3",)):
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
    webtoon_root = os.path.join(ROOT, "images", "webtoon")
    dates = []
    if os.path.isdir(webtoon_root):
        dates = sorted(
            d for d in os.listdir(webtoon_root)
            if re.match(r"^\d{4}-\d{2}-\d{2}$", d) and os.path.isdir(os.path.join(webtoon_root, d))
        )
    for date in dates:
        files = rel_files("images/webtoon/" + date, (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"))
        if not files:
            continue
        items.append({
            "key": "webtoon:" + date,
            "kind": "webtoon",
            "title": "🎨 예습 웹툰 " + date,
            "date": date,
            "bytes": sum(size_of(f) for f in files),
            "files": files,
        })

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
