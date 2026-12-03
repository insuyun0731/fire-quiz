#!/usr/bin/env python3
"""tools/handle_error_reports.py 단위 테스트 — 네트워크 없이 돈다."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
import tools.handle_error_reports as he  # noqa: E402
import tools.memory_manager as mm  # noqa: E402


def report(**kw):
    base = {
        "id": "err_test1", "page": "index", "round": "2026-12-03 오후", "q_num": 12,
        "reason": "정답이 틀림", "memo": "원문과 다릅니다", "prompt": "배출구별 배출량",
        "status": "open", "at": "2026-12-03T22:00:00+09:00",
    }
    base.update(kw)
    return base


class FindQuestionTest(unittest.TestCase):
    def test_finds_in_archive_by_round_and_number(self):
        found = he.find_question(report())
        self.assertIsNotNone(found)
        self.assertEqual(found["page"], "index")
        self.assertEqual(str(found["question"]["id"]), "12")
        self.assertIn("archives/index/2026-12-03-pm.json", found["source"])

    def test_falls_back_to_prompt(self):
        found = he.find_question(report(page="pe", round="", q_num=None,
                                       prompt="제연설비의 성능확인에서 배출구별 배출량은 배출구별 설계 배출량의"))
        self.assertIsNotNone(found)
        self.assertEqual(found.get("matchedBy"), "prompt")

    def test_unknown_question_returns_none(self):
        self.assertIsNone(he.find_question(report(round="1999-01-01 오전", q_num=999, prompt="없는 지문")))


class AnalyzeTest(unittest.TestCase):
    def test_trivial_answer_report_is_confirmed(self):
        rep = report(page="pe", round="2026-12-02 오후", q_num=6, reason="문항이 지엽적임")
        rows = he.analyze_reports([rep])
        self.assertEqual(rows[0]["status"], "confirmed")
        self.assertEqual(rows[0]["suggest"]["action"], "invalidate")

    def test_clean_question_needs_review(self):
        rows = he.analyze_reports([report()])
        self.assertIn(rows[0]["status"], ("needs_review", "probable"))
        self.assertEqual(rows[0]["found"]["q_num"], 12)

    def test_closed_report_is_skipped(self):
        rows = he.analyze_reports([report(status="resolved")])
        self.assertTrue(rows[0]["skip"])

    def test_missing_question_is_needs_review(self):
        rows = he.analyze_reports([report(round="1999-01-01 오전", q_num=999, prompt="없음")])
        self.assertEqual(rows[0]["why"], "신고가 가리키는 문항을 찾지 못했습니다")


class ApplyTest(unittest.TestCase):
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
            mock.patch.object(he, "now_iso", return_value="2026-12-03T22:30:00+09:00"),
        ]
        for p in self.patches:
            p.start()
        rec = mm.make_record(
            "fact", "NFTC 501", "거실제연설비 배출량",
            "배출구별 배출량은 설계 배출량의 80 % 이상이다.",
            ["nftc:NFTC 501 2.3.1.1", "artifact:2026-12-03 퀴즈"],
            rid="mem_fact_nftc-501-거실제연설비",
        )
        store = {
            "v": 1, "storeRev": 1, "updatedAt": "2026-12-03T21:00:00+09:00",
            "baseUpdatedAt": "2026-12-03T12:00:00+00:00",
            "records": [rec],
            "corrections": [], "proposals": [], "meta": {"counts": {}},
        }
        mm.save_store(store)
        self.puts = []
        self.reports_payload = {"reports": [report()], "updatedAt": "2026-12-03T21:00:00+09:00"}
        self.corr_payload = None

        def fetch(key):
            if key == he.KEY_REPORTS:
                return json.loads(json.dumps(self.reports_payload)), "2026-12-03T21:00:00"
            return json.loads(json.dumps(self.corr_payload)) if self.corr_payload else None, None

        def put(key, payload):
            self.puts.append((key, json.loads(json.dumps(payload))))
            if key == he.KEY_CORRECTIONS:
                self.corr_payload = payload

        self.fetch_patch = mock.patch.object(he, "fetch_row", side_effect=fetch)
        self.put_patch = mock.patch.object(he, "put_row", side_effect=put)
        self.fetch_patch.start()
        self.put_patch.start()

    def tearDown(self):
        self.fetch_patch.stop()
        self.put_patch.stop()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def _analysis(self):
        return he.analyze_reports([report()])[0]

    def test_apply_invalidate_records_correction_and_resolves_report(self):
        a = self._analysis()
        result = he.apply_correction(a, "invalidate", "원문과 불일치", "", "테스터",
                                     ["nftc:NFTC 501 2.3.1.1"], None)
        self.assertFalse(result["dryRun"])
        self.assertEqual(result["correction"]["status"], "invalidated")
        self.assertEqual(result["correction"]["effective"], "exclude")
        self.assertEqual(result["report"]["status"], "resolved")
        self.assertTrue(result["memory"]["ok"])
        keys = [k for k, _ in self.puts]
        self.assertIn(he.KEY_CORRECTIONS, keys)
        self.assertIn(he.KEY_REPORTS, keys)
        store = mm.load_store()
        self.assertEqual(len(store["corrections"]), 1)
        self.assertEqual(store["corrections"][0]["record_id"], "mem_fact_nftc-501-거실제연설비")

    def test_apply_twice_is_refused(self):
        a = self._analysis()
        he.apply_correction(a, "invalidate", "이유", "", "테스터", ["nftc:NFTC 501 2.3.1.1"], None)
        with self.assertRaises(he.ReportError):
            he.apply_correction(a, "invalidate", "이유", "", "테스터", ["nftc:NFTC 501 2.3.1.1"], None)

    def test_apply_requires_approver(self):
        with self.assertRaises(he.ReportError):
            he.apply_correction(self._analysis(), "invalidate", "이유", "", "", ["x", "y"], None)

    def test_apply_without_found_question_is_refused(self):
        a = {"id": "err_x", "found": None}
        with self.assertRaises(he.ReportError):
            he.apply_correction(a, "invalidate", "이유", "", "테스터", ["x", "y"], None)

    def test_unknown_memory_id_is_refused(self):
        a = self._analysis()
        with self.assertRaises(he.ReportError):
            he.apply_correction(a, "invalidate", "이유", "", "테스터", ["x", "y"], "mem_없는-레코드")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.inp = Path(self.tmp.name) / "reports.json"
        self.inp.write_text(json.dumps({"sync_key": he.KEY_REPORTS,
                                        "payload": {"reports": [report()]}}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_cli_analysis_exit_0(self):
        self.assertEqual(he.main(["--input", str(self.inp), "--json"]), 0)

    def test_cli_apply_without_id_exit_2(self):
        self.assertEqual(he.main(["--input", str(self.inp), "--apply"]), 2)

    def test_cli_dry_run_preview(self):
        rc = he.main(["--input", str(self.inp), "--apply", "--report-id", "err_test1",
                      "--action", "invalidate", "--reason", "테스트", "--approved-by", "테스터",
                      "--dry-run", "--json"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
