#!/usr/bin/env python3
"""tools/verify_content.py 단위 테스트 — 네트워크 없이 돈다.

    python3 -m unittest discover -s tools/tests -v
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
import tools.verify_content as vc  # noqa: E402


def q_choice(qid=1, prompt="스프링클러설비 가지배관의 유속은 얼마를 초과할 수 없는가?", ai=2, ref="NFTC 103 · 가지배관 유속"):
    return {
        "id": qid, "ref": ref, "type": "choice",
        "prompt": prompt,
        "choices": ["3 ㎧", "5 ㎧", "6 ㎧", "10 ㎧"],
        "answerIndex": ai,
        "explain": '<div class="ex-lead"><span class="ex-answer">정답 · 6 ㎧</span></div>',
    }


def q_blank(qid=2, prompt="옥내소화전설비의 수원은 설치개수에 (   ) ㎥를 곱한 양 이상이어야 한다. (숫자만 입력)", answers=None, ref="NFTC 102 · 수원"):
    return {
        "id": qid, "ref": ref, "type": "blank", "prompt": prompt,
        "answers": answers if answers is not None else ["2.6"],
        "explain": '<div class="ex-lead"><span class="ex-answer">정답 · 2.6 ㎥</span></div>',
    }


class SchemaTest(unittest.TestCase):
    def test_valid_choice_has_no_error(self):
        issues = vc.check_schema(q_choice(), 0)
        self.assertEqual([i for i in issues if i["level"] == "error"], [])

    def test_three_choices_is_error(self):
        q = q_choice()
        q["choices"] = q["choices"][:3]
        codes = [i["code"] for i in vc.check_schema(q, 0)]
        self.assertIn("E-CHOICES", codes)

    def test_answer_index_out_of_range(self):
        q = q_choice(ai=4)
        codes = [i["code"] for i in vc.check_schema(q, 0)]
        self.assertIn("E-ANSWER-INDEX", codes)

    def test_duplicate_choice_text(self):
        q = q_choice()
        q["choices"][1] = q["choices"][2]
        codes = [i["code"] for i in vc.check_schema(q, 0)]
        self.assertIn("E-CHOICES-DUP", codes)

    def test_blank_without_answers(self):
        codes = [i["code"] for i in vc.check_schema(q_blank(answers=[]), 0)]
        self.assertIn("E-ANSWERS", codes)

    def test_missing_prompt_and_type(self):
        codes = [i["code"] for i in vc.check_schema({"id": 1}, 0)]
        self.assertIn("E-PROMPT", codes)
        self.assertIn("E-TYPE", codes)


class BlockedTrivialTest(unittest.TestCase):
    def test_prompt_asking_article_number_is_error(self):
        q = q_choice(prompt="특별피난계단의 구조는 소방시설법 시행령 몇 조에 있는가?")
        codes = [i["code"] for i in vc.check_blocked(q)]
        self.assertIn("E-TRIVIAL-ARTICLE", codes)

    def test_answer_article_number_is_error(self):
        q = q_choice(prompt="계단참 설치 기준이 되는 조문을 고르시오.")
        q["choices"] = ["제8조", "제9조", "제10조", "제11조"]
        q["answerIndex"] = 0
        codes = [i["code"] for i in vc.check_blocked(q)]
        self.assertIn("E-TRIVIAL-ANSWER", codes)

    def test_answer_year_is_error(self):
        q = q_blank(prompt="이 조항이 신설된 연도는?", answers=["2024"])
        codes = [i["code"] for i in vc.check_blocked(q)]
        self.assertIn("E-TRIVIAL-ANSWER", codes)

    def test_decimal_answer_is_not_clause(self):
        codes = [i["code"] for i in vc.check_blocked(q_blank(answers=["12.5"]))]
        self.assertEqual(codes, [])

    def test_citation_inside_prompt_is_fine(self):
        q = q_choice(prompt="「소방시설법」 제2조에서 '소방시설등'에 포함되지 않는 것은?")
        codes = [i["code"] for i in vc.check_blocked(q)]
        self.assertEqual(codes, [])


class DistributionTest(unittest.TestCase):
    def test_all_answers_same_index_warns(self):
        qs = [q_choice(qid=i, ai=0) for i in range(1, 11)]
        codes = [i["code"] for i in vc.check_distribution(qs)]
        self.assertIn("W-ANSWER-DIST", codes)

    def test_balanced_is_quiet(self):
        qs = [q_choice(qid=i, ai=i % 4) for i in range(12)]
        self.assertEqual(vc.check_distribution(qs), [])


class RefTest(unittest.TestCase):
    def setUp(self):
        self.corpus = vc.load_corpus()

    def test_existing_nftc_maps(self):
        issues = vc.check_refs(q_choice(ref="NFTC 103 · 가지배관 유속 2.5.10.1"), self.corpus)
        self.assertEqual([i for i in issues if i["code"] == "W-REF-MISSING"], [])

    def test_missing_file_warns(self):
        issues = vc.check_refs(q_choice(ref="NFTC 108 · 충전비"), self.corpus)
        self.assertIn("W-REF-MISSING", [i["code"] for i in issues])

    def test_missing_file_is_error_in_strict(self):
        issues = vc.check_refs(q_choice(ref="NFTC 108 · 충전비"), self.corpus, strict=True)
        self.assertIn("W-REF-MISSING", [i["code"] for i in issues if i["level"] == "error"])

    def test_clause_not_found_warns(self):
        issues = vc.check_refs(q_choice(ref="NFTC 501 · 9.9.9.9"), self.corpus)
        self.assertIn("W-REF-CLAUSE", [i["code"] for i in issues])

    def test_conceptual_ref_is_ignored(self):
        self.assertEqual(vc.check_refs(q_choice(ref="제연 · 성층화와 중성대"), self.corpus), [])


class CalcTest(unittest.TestCase):
    def test_correct_calc_passes(self):
        q = q_blank(prompt="옥내소화전 2개일 때 수원은 (   ) ㎥ 이상이다.", answers=["5.2"])
        q["calc"] = {"formula": "n * 2.6", "variables": {"n": 2}, "unit": "㎥"}
        self.assertEqual([i for i in vc.check_calc(q) if i["level"] == "error"], [])

    def test_wrong_value_is_error(self):
        q = q_blank(prompt="수원은 (   ) ㎥ 이상이다.", answers=["5.0"])
        q["calc"] = {"formula": "n * 2.6", "variables": {"n": 2}, "unit": "㎥"}
        self.assertIn("E-CALC-MISMATCH", [i["code"] for i in vc.check_calc(q)])

    def test_within_one_percent_passes(self):
        q = q_blank(prompt="수원은 (   ) ㎥ 이상이다.", answers=["5.21"])
        q["calc"] = {"formula": "n * 2.6", "variables": {"n": 2}, "unit": "㎥"}
        self.assertEqual([i for i in vc.check_calc(q) if i["level"] == "error"], [])

    def test_unit_mismatch_is_error(self):
        q = q_blank(prompt="차압은 (   ) ㎩ 이상이다.", answers=["12.5"])
        q["calc"] = {"formula": "12.5", "unit": "㎫"}
        self.assertIn("E-CALC-UNIT", [i["code"] for i in vc.check_calc(q)])

    def test_unsafe_formula_rejected(self):
        q = q_blank(prompt="x (   ) ㎥", answers=["1"])
        q["calc"] = {"formula": "__import__('os').system('echo hi')", "unit": "㎥"}
        self.assertIn("E-CALC-EXPR", [i["code"] for i in vc.check_calc(q)])

    def test_calc_like_without_meta_is_info(self):
        q = q_blank(prompt="저수량을 계산하시오. 설치개수 2개, 기준 2.6 ㎥일 때 필요한 양을 구하시오.", answers=["5.2"])
        self.assertIn("I-CALC-NOMETA", [i["code"] for i in vc.check_calc(q)])


class SimilarityTest(unittest.TestCase):
    def test_same_page_duplicate_is_error(self):
        bank = [{"src": "index:2026-11-01 오전", "page": "index", "round": "2026-11-01 오전",
                 "id": 3, "prompt": "스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?"}]
        issues = vc.check_similarity([q_choice(prompt="스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?")],
                                     "index", "2026-12-03 오후", bank)
        self.assertIn("E-DUPLICATE", [i["code"] for i in issues])

    def test_other_page_duplicate_is_ignored(self):
        bank = [{"src": "pe:2026-11-01 오전", "page": "pe", "round": "2026-11-01 오전",
                 "id": 3, "prompt": "스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?"}]
        issues = vc.check_similarity([q_choice(prompt="스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?")],
                                     "index", "2026-12-03 오후", bank)
        self.assertEqual(issues, [])

    def test_review_reask_is_not_blocked(self):
        bank = [{"src": "index:2026-11-01 오전", "page": "index", "round": "2026-11-01 오전",
                 "id": 3, "prompt": "스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?"}]
        q = q_choice(prompt="스프링클러설비 가지배관의 유속은 초과할 수 없는 값은 얼마인가?",
                     ref="복습 · 가지배관 유속(11-01 오답)")
        issues = vc.check_similarity([q], "index", "2026-12-03 오후", bank)
        self.assertIn("I-REASK", [i["code"] for i in issues])
        self.assertNotIn("E-DUPLICATE", [i["code"] for i in issues])

    def test_same_round_excluded(self):
        bank = [{"src": "index:2026-12-03 오후", "page": "index", "round": "2026-12-03 오후",
                 "id": 1, "prompt": q_choice()["prompt"]}]
        self.assertEqual(vc.check_similarity([q_choice()], "index", "2026-12-03 오후", bank), [])


class G2Test(unittest.TestCase):
    def setUp(self):
        self.corpus = vc.load_corpus()

    def _q(self, evidence, checks):
        q = q_choice()
        q["review"] = {"evidence": evidence, "checks": checks}
        return q

    def _ev(self, source="NFTC 501 2.3.1.1", quote="400제곱미터미만으로구획된예상제연구역은바닥면적1제곱미터당1세제곱미터매분이상으로배출해야한다"):
        return {"source": source, "quote": quote, "effective": "2024-10-01",
                "conditions": ["400 ㎡ 미만 거실"], "exceptions": []}

    def test_ai_agreement_alone_never_passes(self):
        row = vc.check_g2(self._q([], [{"by": "AI:claude", "role": "ai", "verdict": "agree"},
                                      {"by": "AI:gpt", "role": "ai", "verdict": "agree"}]), self.corpus)
        self.assertFalse(row["passed"])
        self.assertTrue(row["ai_only"])

    def _quote(self, num):
        text = self.corpus.get(num, "")
        # 본문에서 문장 하나를 그대로 떼어 낸다(정규화 비교만 하므로 줄바꿈은 상관없다).
        m = re.search(r"[^\n]{40,90}", text[300:])
        return m.group(0) if m else ""

    def test_verbatim_evidence_with_two_sources_passes(self):
        quote1, quote2 = self._quote("501"), self._quote("102")
        self.assertTrue(quote1 and quote2)
        ev1 = {"source": "NFTC 501 2.3.1.1", "quote": quote1, "effective": "2024-10-01",
               "conditions": [], "exceptions": []}
        ev2 = {"source": "NFTC 102 2.3", "quote": quote2, "effective": "2024-07-01",
               "conditions": [], "exceptions": []}
        row = vc.check_g2(self._q([ev1, ev2], []), self.corpus)
        self.assertTrue(row["passed"], row["reasons"])
        self.assertGreaterEqual(len({r["source"] for r in row["rows"] if r["verbatim"]}), 2)

    def test_one_source_and_no_human_still_fails(self):
        quote = self._quote("501")
        ev = {"source": "NFTC 501 2.3.1.1", "quote": quote, "effective": "2024-10-01",
              "conditions": [], "exceptions": []}
        row = vc.check_g2(self._q([ev], []), self.corpus)
        self.assertFalse(row["passed"])

    def test_human_approval_with_verbatim_passes(self):
        ev = {"source": "NFTC 102 2.3", "quote": "옥내소화전설비의 수원은 그 저수량이 옥내소화전의 설치개수가 가장 많은 층의 설치개수",
              "effective": "2024-07-01", "conditions": [], "exceptions": []}
        row = vc.check_g2(self._q([ev], [{"by": "윤인수", "role": "human", "verdict": "approve"}]), self.corpus)
        if ev["quote"] and vc.norm(ev["quote"]) in vc.norm(self.corpus.get("102", "")):
            self.assertTrue(row["passed"])
        else:
            self.assertFalse(row["passed"])

    def test_missing_conditions_field_fails(self):
        ev = self._ev()
        ev.pop("conditions")
        row = vc.check_g2(self._q([ev], [{"by": "윤인수", "role": "human", "verdict": "approve"}]), self.corpus)
        self.assertFalse(row["passed"])

    def test_no_evidence_fails(self):
        row = vc.check_g2(self._q([], [{"by": "윤인수", "role": "human", "verdict": "approve"}]), self.corpus)
        self.assertFalse(row["passed"])


class RoundGateTest(unittest.TestCase):
    def setUp(self):
        self.corpus = vc.load_corpus()
        self.qs = [q_choice(qid=i, ai=i % 4, prompt=f"문항 {i} — 스프링클러설비 배관 구경과 유속 기준을 설명하시오.",
                            ref="NFTC 103 · 배관") for i in range(1, 13)]
        self.qs.append(q_blank(qid=20))

    def test_clean_round_publishes(self):
        r = vc.verify_round("index", "테스트 회차", self.qs, self.corpus, [], g2_mode="advisory")
        self.assertEqual(r["decision"], "publish")

    def test_error_holds(self):
        bad = list(self.qs) + [q_choice(qid=99, ai=9)]
        r = vc.verify_round("index", "테스트 회차", bad, self.corpus, [], g2_mode="advisory")
        self.assertEqual(r["decision"], "hold")

    def test_g2_require_holds_without_evidence(self):
        r = vc.verify_round("index", "테스트 회차", self.qs, self.corpus, [], g2_mode="require")
        self.assertEqual(r["decision"], "hold")
        self.assertEqual(r["g2"]["mode"], "require")

    def test_quarantine_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(vc, "QUAR_DIR", Path(tmp)):
                bad = list(self.qs) + [q_choice(qid=99, ai=9)]
                r = vc.verify_round("index", "테스트 회차", bad, self.corpus, [], g2_mode="advisory")
                written = vc.quarantine([r], {"version": 1})
                self.assertEqual(len(written), 1)
                data = json.loads((Path(tmp) / Path(written[0]).name).read_text(encoding="utf-8"))
                self.assertEqual(data["decision"] if "decision" in data else data["decisions"]["decision"], "hold")


class CliTest(unittest.TestCase):
    def _round_file(self, tmp, questions):
        p = Path(tmp) / "round.json"
        p.write_text(json.dumps({"page": "index", "round": "테스트 회차", "questions": questions},
                                ensure_ascii=False), encoding="utf-8")
        return str(p)

    def test_cli_pass_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = self._round_file(tmp, [q_choice(qid=i, ai=i % 4) for i in range(1, 5)])
            rc = vc.main(["--file", f, "--json", "--no-quarantine", "--g2", "off"])
            self.assertEqual(rc, 0)

    def test_cli_content_fail_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = self._round_file(tmp, [q_choice(ai=9)])
            with mock.patch.object(vc, "QUAR_DIR", Path(tmp)):
                rc = vc.main(["--file", f, "--json", "--g2", "off"])
            self.assertEqual(rc, 2)

    def test_cli_missing_file_exit_3(self):
        rc = vc.main(["--file", "/no/such/file.json", "--json"])
        self.assertEqual(rc, 3)

    def test_cli_current_pages_pass(self):
        rc = vc.main(["--page", "all", "--json", "--no-quarantine", "--g2", "advisory"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
