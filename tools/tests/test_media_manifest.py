#!/usr/bin/env python3
"""tools/media-manifest.py 단위 테스트 — 네트워크 없이 돈다.

    python3 -m unittest discover -s tools/tests -v

확인하는 것
  · 날짜 폴더에 회차 폴더(ep3·ep4·ep5)가 있으면 편별 항목이 따로 생기고,
    각 항목에 뷰어 URL·표지·전 컷이 들어간다.
  · 예전에 저장한 webtoon:YYYY-MM-DD 기록이 사라지지 않도록 날짜 전체 항목이 남는다.
  · 회차 폴더가 없는 날짜(panel/)는 예전처럼 날짜당 항목 하나다.
  · 앞으로의 A/B 편(ep6a·ep6b)도 편별 ID·이름으로 갈린다.
"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("media_manifest", ROOT / "tools" / "media-manifest.py")
mm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mm)


def write(path, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def viewer_page(root, name, folder, title, kicker="현장 웹툰 · 제5화"):
    write(root / name, (
        "<!doctype html><html><body>"
        '<div class="cover-in"><span class="cover-kicker">%s</span>'
        "<h1>%s</h1><p class=\"cover-sub\">부제</p><p class=\"cover-by\">작가</p></div>"
        '<img src="images/webtoon/%s/p000.jpg" alt="표지">'
        "</body></html>" % (kicker, title, folder)
    ))


class WebtoonManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self._old_root = mm.ROOT
        mm.ROOT = str(self.root)

    def tearDown(self):
        mm.ROOT = self._old_root
        self.tmp.cleanup()

    def build(self):
        mm.build()
        return json.loads((self.root / "media-manifest.json").read_text(encoding="utf-8"))

    def by_key(self, manifest):
        return {it["key"]: it for it in manifest["items"]}

    def make_multi_episode_day(self):
        r = self.root
        for ep, cuts in (("ep3", 3), ("ep4", 2)):
            write(r / "images/webtoon/2026-12-04" / ep / "cover.jpg", b"c" * 100)
            for i in range(1, cuts + 1):
                write(r / "images/webtoon/2026-12-04" / ep / ("c%02d.jpg" % i), b"i" * 10)
        write(r / "images/webtoon/2026-12-04/ep5/p000.jpg", b"p" * 200)
        write(r / "images/webtoon/2026-12-04/ep5/p001.jpg", b"p" * 20)
        viewer_page(r, "preview-1204-4.html", "2026-12-04/ep3", "물이 오는 시간", "현장 웹툰 · 제3화")
        viewer_page(r, "preview.html", "2026-12-04/ep5", "거품이<br>덮는 시간")

    def test_episodes_get_their_own_items(self):
        self.make_multi_episode_day()
        items = self.by_key(self.build())

        self.assertIn("webtoon:2026-12-04-ep5", items)
        ep5 = items["webtoon:2026-12-04-ep5"]
        self.assertEqual(ep5["url"], "preview.html")
        self.assertEqual(ep5["cover"], "images/webtoon/2026-12-04/ep5/p000.jpg")
        self.assertEqual(ep5["files"], [
            "images/webtoon/2026-12-04/ep5/p000.jpg",
            "images/webtoon/2026-12-04/ep5/p001.jpg",
        ])
        self.assertEqual(ep5["bytes"], 220)
        self.assertIn("제5화", ep5["title"])
        self.assertIn("거품이 덮는 시간", ep5["title"])

        ep3 = items["webtoon:2026-12-04-ep3"]
        self.assertEqual(ep3["url"], "preview-1204-4.html")
        self.assertEqual(ep3["cover"], "images/webtoon/2026-12-04/ep3/cover.jpg")
        self.assertEqual(len(ep3["files"]), 4)

    def test_legacy_date_item_stays_for_saved_downloads(self):
        self.make_multi_episode_day()
        items = self.by_key(self.build())

        legacy = items["webtoon:2026-12-04"]
        self.assertEqual(legacy["kind"], "webtoon")
        self.assertEqual(len(legacy["files"]), 4 + 3 + 2)   # ep3 4 + ep4 3 + ep5 2
        self.assertEqual(legacy["bytes"], sum(
            len(p.read_bytes()) for p in (self.root / "images/webtoon/2026-12-04").rglob("*.jpg")
        ))
        self.assertIn("전체 회차", legacy["title"])

    def test_every_file_of_an_episode_is_listed(self):
        self.make_multi_episode_day()
        items = self.by_key(self.build())
        on_disk = sorted(
            str(p.relative_to(self.root)).replace("\\", "/")
            for p in (self.root / "images/webtoon/2026-12-04/ep5").iterdir()
        )
        self.assertEqual(items["webtoon:2026-12-04-ep5"]["files"], [f for f in on_disk])

    def test_single_folder_day_keeps_one_item(self):
        r = self.root
        write(r / "images/webtoon/2026-12-02/panel/cover.jpg")
        write(r / "images/webtoon/2026-12-02/panel/c01.jpg")
        write(r / "preview-1202.html", '<img src="images/webtoon/2026-12-02/panel/c01.jpg">')

        items = self.by_key(self.build())
        self.assertEqual([k for k in items if k.startswith("webtoon:")], ["webtoon:2026-12-02"])
        self.assertEqual(items["webtoon:2026-12-02"]["url"], "preview-1202.html")
        self.assertEqual(len(items["webtoon:2026-12-02"]["files"]), 2)

    def test_ab_episodes_get_separate_ids(self):
        r = self.root
        write(r / "images/webtoon/2026-12-05/ep6a/cover.jpg")
        write(r / "images/webtoon/2026-12-05/ep6b/cover.jpg")

        items = self.by_key(self.build())
        self.assertIn("webtoon:2026-12-05-ep6a", items)
        self.assertIn("webtoon:2026-12-05-ep6b", items)
        self.assertIn("제6화 A", items["webtoon:2026-12-05-ep6a"]["title"])
        self.assertIn("제6화 B", items["webtoon:2026-12-05-ep6b"]["title"])
        self.assertIn("webtoon:2026-12-05", items)

    def test_old_dates_are_not_dropped(self):
        r = self.root
        write(r / "images/webtoon/2026-12-02/panel/c01.jpg")
        write(r / "images/webtoon/2026-12-04/ep3/c01.jpg")
        write(r / "images/webtoon/2026-12-04/ep4/c01.jpg")

        keys = [it["key"] for it in self.build()["items"] if it["kind"] == "webtoon"]
        self.assertEqual(keys, [
            "webtoon:2026-12-02",
            "webtoon:2026-12-04-ep3",
            "webtoon:2026-12-04-ep4",
            "webtoon:2026-12-04",
        ])


if __name__ == "__main__":
    unittest.main()
