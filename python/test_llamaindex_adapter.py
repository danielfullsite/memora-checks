# SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
import unittest

from memora_checks import check
from memora_checks.adapters.llamaindex import to_cases


@dataclass
class Node:
    node_id: str


@dataclass
class NodeWithScore:
    node: Node
    score: float


class LlamaIndexAdapterTest(unittest.TestCase):
    def test_first_hit_and_empty_query(self):
        hits = [[NodeWithScore(Node("shipping"), 0.9), NodeWithScore(Node("returns"), 0.8)], []]
        self.assertEqual(
            to_cases(hits, ["returns", None], questions=["First", "Second"]),
            [
                {"question": "First", "expected": "returns", "actual": "shipping"},
                {"question": "Second", "expected": None, "actual": None},
            ],
        )

    def test_stable_labels_work_with_paired_checks(self):
        before = to_cases([[NodeWithScore(Node("a"), 0.8)]], ["a"], questions=["A"])
        after = to_cases([[NodeWithScore(Node("b"), 0.9)]], ["a"], questions=["A"])
        self.assertEqual(check(before, after).losses, 1)

    def test_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "Provide one expected ID"):
            to_cases([[]], [], questions=["A"])
        with self.assertRaisesRegex(ValueError, "Provide one question"):
            to_cases([[]], [None], questions=["A", "B"])

    def test_questions_are_required(self):
        with self.assertRaises(TypeError):
            to_cases([[]], [None])
        with self.assertRaisesRegex(ValueError, "Provide one question"):
            to_cases([[]], [None], questions=None)

    def test_rejects_malformed_results_and_missing_ids(self):
        for result in (None, (), [object()], [NodeWithScore(object(), 0.8)],
                       [NodeWithScore(Node(None), 0.8)], [NodeWithScore(Node(""), 0.8)]):
            with self.subTest(result=result), self.assertRaises(ValueError):
                to_cases([result], ["returns"], questions=["First"])
