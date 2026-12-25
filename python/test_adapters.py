# SPDX-License-Identifier: Apache-2.0
import unittest

from memora_checks import check
from memora_checks.adapters.chroma import to_cases


class ChromaAdapterTest(unittest.TestCase):
    def test_first_hit_per_question_and_empty_results(self):
        result = {
            "ids": [["shipping", "returns"], [], ["contact"]],
            "documents": [["Ship", "Return"], [], ["Contact"]],
        }
        questions = ["How do I return it?", "Is it free?", "Who do I call?"]
        self.assertEqual(
            to_cases(result, ["returns", None, "contact"], questions=questions),
            [
                {"question": questions[0], "expected": "returns", "actual": "shipping"},
                {"question": questions[1], "expected": None, "actual": None},
                {"question": questions[2], "expected": "contact", "actual": "contact"},
            ],
        )

    def test_positional_labels_work_with_paired_checks(self):
        before = to_cases({"ids": [["a"], []]}, ["a", None])
        after = to_cases({"ids": [["b"], []]}, ["a", None])
        self.assertEqual(check(before, after).losses, 1)

    def test_rejects_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            to_cases({"ids": [["a"], []]}, ["a"])
        with self.assertRaises(ValueError):
            to_cases({"ids": [["a"]]}, ["a"], questions=["Q1", "Q2"])

    def test_rejects_missing_or_flat_ids(self):
        for result in ({}, {"ids": None}, {"ids": ["abc"]}):
            with self.subTest(result=result), self.assertRaises(ValueError):
                to_cases(result, ["abc"])
