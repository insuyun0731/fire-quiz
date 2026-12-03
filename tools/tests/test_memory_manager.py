#!/usr/bin/env python3
"""tools/memory_manager.py 단위 테스트 — 네트워크 없이 돈다.

    python3 -m unittest discover -s tools/tests -v
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import tools.memory_manager as mm  # noqa: E402

FIXTURE = HERE / "fixture_quiz_sync.json"


class MemoryManagerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.store_path = base / "data" / "ai-memory.json"
        self.md_path = base / "data" / "AI-MEMORY.md"
        self.history_path = base / "data" / "ai-memory-history.jsonl"
        self.patches = [
            mock.patch.object(mm, "STORE_PATH", self.store_path),
            mock.patch.object(mm, "MD_PATH", self.md_path),
            mock.patch.object(mm, "HISTORY_PATH", self.history_path),
        ]
        for p in self.patches:
            p.start()
        rows = json.loads(FIXTURE.read_text(encoding="utf-8"))["rows"]
        self.source = {r["sync_key"]: r["payload"] for r in rows}
        self.store = mm.build_seed(self.source)
        mm.save_store(self.store)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    # ── 시드
    def test_seed_policy_and_counts(self):
        recs = self.store["records"]
        kinds = [r["kind"] for r in recs]
        self.assertEqual(kinds.count("preference"), 9)
        self.assertEqual(kinds.count("fact"), 10)  # 큐레이션 8 + 시험 목표 + 출제 이력
        self.assertEqual(len(self.store["corrections"]), 2)
        for r in recs:
            self.assertEqual(set(mm.REQUIRED_FIELDS) - set(r), set(), r["id"])
            if r["status"] == "active":
                self.assertGreaterEqual(len(set(r["evidence"])), 2, r["id"])
            if r["kind"] == "inference":
                self.assertTrue(r["review_after"], r["id"])
            if r["kind"] in ("fact", "preference"):
                self.assertEqual(r["confidence"], 1.0, r["id"])

    def test_seed_isolates_thin_evidence_to_review(self):
        weak = [r for r in self.store["records"] if r["id"] == "mem_inference_nftc-607"]
        self.assertEqual(len(weak), 1)
        self.assertEqual(weak[0]["status"], "review")
        self.assertLess(len(weak[0]["evidence"]), 2)
        # 같은 주제 2건 이상은 active
        n103 = [r for r in self.store["records"] if r["id"] == "mem_inference_nftc-103"][0]
        self.assertEqual(n103["status"], "active")
        self.assertEqual(n103["review_after"], mm.days_after(14))

    def test_seed_derives_from_real_data(self):
        ids = {r["id"] for r in self.store["records"]}
        self.assertIn("mem_inference_피난공학-aset-rset", ids)      # AI 요청 2건에서
        self.assertIn("mem_inference_공부-리듬", ids)               # 트래커
        self.assertIn("mem_fact_출제-이력", ids)                    # notes.md
        self.assertIn("mem_inference_nftc-203-지하주차장-보-구획", ids)  # 반복 함정

    def test_seed_cli_writes_history_file(self):
        self.assertEqual(mm.main(["seed", "--from-file", str(FIXTURE)]), 0)
        lines = [json.loads(x) for x in self.history_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(lines[0]["action"], "seed")
        self.assertEqual(sum(1 for x in lines if x["action"] == "import-correction"), 2)

    # ── 제안 → 병합
    def test_propose_adds_pending(self):
        rc = mm.main(["propose", "--kind", "fact", "--topic", "테스트 사실",
                      "--title", "테스트", "--body", "본문",
                      "--evidence", "src:a;;src:b", "--agent", "@gaeng90"])
        self.assertEqual(rc, 0)
        s = mm.load_store()
        self.assertEqual(len(s["proposals"]), 1)
        p = s["proposals"][0]
        self.assertEqual(p["status"], "pending")
        self.assertEqual(p["evidence"], ["src:a", "src:b"])

    def test_merge_new_and_duplicate_rev(self):
        mm.main(["propose", "--kind", "inference", "--topic", "테스트 주제",
                 "--title", "새 추론", "--body", "v1", "--evidence", "a;;b",
                 "--confidence", "0.7", "--agent", "@meokkongibuha9"])
        mm.main(["merge"])
        s = mm.load_store()
        rec = [r for r in s["records"] if r["topic"] == "테스트 주제"][0]
        self.assertEqual((rec["rev"], rec["status"]), (1, "active"))

        # 같은 topic·title 로 다시 제안 → rev++ 이고 옛 버전이 이력에 남는다
        mm.main(["propose", "--kind", "inference", "--topic", "테스트 주제",
                 "--title", "새 추론", "--body", "v2", "--evidence", "a;;b;;c",
                 "--confidence", "0.8", "--agent", "@meokkongibuha9"])
        mm.main(["merge"])
        s = mm.load_store()
        same = [r for r in s["records"] if r["topic"] == "테스트 주제"]
        self.assertEqual(len(same), 1)
        self.assertEqual(same[0]["rev"], 2)
        self.assertEqual(same[0]["body"], "v2")
        lines = [json.loads(x) for x in self.history_path.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(x["action"] == "merge" and x["before"]["body"] == "v1" for x in lines))

    def test_merge_dry_run_does_not_persist(self):
        mm.main(["propose", "--kind", "fact", "--topic", "드라이", "--title", "t",
                 "--body", "b", "--evidence", "a;;b", "--agent", "x"])
        before = self.store_path.read_text(encoding="utf-8")
        mm.main(["merge", "--dry-run"])
        self.assertEqual(before, self.store_path.read_text(encoding="utf-8"))
        self.assertEqual(mm.load_store()["proposals"][0]["status"], "pending")

    # ── 정정
    def test_correct_supersedes_and_records(self):
        target = "mem_fact_nftc-103-교차배관-수직배수배관"
        rc = mm.main(["correct", "--id", target, "--before", "50/40", "--after", "40/50",
                      "--reason", "원문 대조", "--evidence", "nftc:103;;notes:x",
                      "--approved-by", "윤인수"])
        self.assertEqual(rc, 0)
        s = mm.load_store()
        old = [r for r in s["records"] if r["id"] == target][0]
        self.assertEqual(old["status"], "superseded")
        self.assertEqual(old["rev"], 2)
        corr = [r for r in s["records"] if r["kind"] == "correction" and r["supersedes"] == target]
        self.assertEqual(len(corr), 1)
        self.assertEqual(corr[0]["status"], "active")
        self.assertEqual(len(s["corrections"]), 3)
        self.assertEqual(s["corrections"][-1]["approved_by"], "윤인수")

    def test_correct_requires_evidence_and_approver(self):
        with self.assertRaises(SystemExit):
            mm.main(["correct", "--id", "mem_fact_nftc-108-분말소화설비",
                     "--before", "a", "--after", "b", "--reason", "r",
                     "--evidence", "only-one", "--approved-by", "윤인수"])
        with self.assertRaises(SystemExit):
            mm.main(["correct", "--id", "mem_fact_nftc-108-분말소화설비",
                     "--before", "a", "--after", "b", "--reason", "r",
                     "--evidence", "a;;b"])

    def test_correction_proposal_without_approver_is_held(self):
        with self.assertRaises(SystemExit):
            mm.main(["propose", "--kind", "correction", "--topic", "NFTC 108",
                     "--title", "정정 제안", "--body", "b", "--evidence", "a;;b",
                     "--agent", "@gaengstar4", "--record-id", "mem_fact_nftc-108-분말소화설비",
                     "--before", "a", "--after", "b"])
        self.assertEqual(len(mm.load_store()["proposals"]), 0)

    def test_correction_proposal_merges_after_approval(self):
        target = "mem_fact_nftc-108-분말소화설비"
        mm.main(["propose", "--kind", "correction", "--topic", "NFTC 108",
                 "--title", "충전비 정정", "--body", "원문 재확인", "--evidence", "nftc:108;;notes:x",
                 "--agent", "@gaeng90", "--record-id", target,
                 "--before", "0.8", "--after", "0.9", "--approved-by", "윤인수"])
        mm.main(["merge"])
        s = mm.load_store()
        old = [r for r in s["records"] if r["id"] == target][0]
        self.assertEqual(old["status"], "superseded")
        self.assertEqual(s["corrections"][-1]["after"], "0.9")
        self.assertEqual(s["proposals"][-1]["status"], "merged")

    # ── 내보내기·문서
    def test_export_context_excludes_review_and_has_rules(self):
        mm.main(["export-context", "--format", "json", "--out", str(Path(self.tmp.name) / "ctx.json")])
        ctx = json.loads((Path(self.tmp.name) / "ctx.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ctx["rules"]), 9)
        titles = [w["title"] for w in ctx["weaknesses"]]
        self.assertNotIn("NFTC 607 취약 — 누적 1건", titles)
        blocked = [b["title"] for b in ctx["blocked"]]
        self.assertIn("NFTC 607 취약 — 누적 1건", blocked)
        self.assertEqual(len(ctx["corrections"]), 2)

    def test_export_prompt_format(self):
        out = mm.render_prompt(mm.build_context(mm.load_store()))
        for token in ("반드시 지킬 제작 규칙", "현재 취약점", "최근 정정", "검토 대기", "교차배관 40 ㎜"):
            self.assertIn(token, out)

    def test_md_sections(self):
        md = self.md_path.read_text(encoding="utf-8")
        for token in ("# 🧠", "## 1. 반드시 지킬 제작 규칙", "## 4. 정정 이력", "export-context"):
            self.assertIn(token, md)
        self.assertIn("mem_fact_nftc-103-교차배관-수직배수배관", md)

    # ── 검사·동기화
    def test_validate_demotes_active_with_one_evidence(self):
        s = mm.load_store()
        rec = next(r for r in s["records"] if r["status"] == "active")
        rec["evidence"] = ["only-one"]
        mm.save_store(s)
        self.assertEqual(mm.main(["validate"]), 1)
        self.assertEqual(mm.main(["validate", "--fix"]), 0)
        s2 = mm.load_store()
        self.assertEqual(next(r for r in s2["records"] if r["id"] == rec["id"])["status"], "review")

    def test_validate_detects_conflicting_facts(self):
        s = mm.load_store()
        base = next(r for r in s["records"] if r["kind"] == "fact" and r["status"] == "active")
        dup = json.loads(json.dumps(base))
        dup["id"] = base["id"] + "-dup"
        dup["body"] = "완전히 다른 값"
        s["records"].append(dup)
        mm.save_store(s)
        problems = mm.validate_store(mm.load_store())
        self.assertTrue(any("상충" in p for p in problems))

    def test_push_aborts_when_server_moved(self):
        s = mm.load_store()
        s["baseUpdatedAt"] = "2026-12-03T00:00:00+00:00"
        mm.save_store(s)
        with mock.patch.object(mm, "fetch_row", return_value=({}, "2026-12-03T01:00:00+00:00")):
            with mock.patch.object(mm, "put_row") as put:
                with self.assertRaises(SystemExit):
                    mm.main(["sync-push"])
                put.assert_not_called()

    def test_push_writes_and_updates_base(self):
        s = mm.load_store()
        s["baseUpdatedAt"] = "2026-12-03T00:00:00+00:00"
        mm.save_store(s)
        with mock.patch.object(mm, "fetch_row", return_value=(s, "2026-12-03T00:00:00+00:00")), \
             mock.patch.object(mm, "put_row", return_value="2026-12-03T02:00:00+00:00") as put:
            self.assertEqual(mm.main(["sync-push"]), 0)
            put.assert_called_once()
        s2 = mm.load_store()
        self.assertEqual(s2["baseUpdatedAt"], "2026-12-03T02:00:00+00:00")
        self.assertEqual(s2["storeRev"], 1)

    def test_sync_pull_writes_server_copy(self):
        s = mm.load_store()
        s["updatedAt"] = "원격"
        with mock.patch.object(mm, "fetch_row", return_value=(s, "2026-12-03T03:00:00+00:00")):
            self.assertEqual(mm.main(["sync-pull"]), 0)
        self.assertEqual(mm.load_store()["baseUpdatedAt"], "2026-12-03T03:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
