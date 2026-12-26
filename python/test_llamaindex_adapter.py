# SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
from types import SimpleNamespace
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

    def test_source_key_uses_first_hit_metadata_or_node_id(self):
        hits = [
            [NodeWithScore(SimpleNamespace(node_id="chunk-1", metadata={"file_name": "returns"}), 0.9),
             NodeWithScore(SimpleNamespace(node_id="chunk-2", metadata={"file_name": "other"}), 0.8)],
            [NodeWithScore(Node("shipping"), 0.8)],
            [NodeWithScore(SimpleNamespace(node_id="billing", metadata={}), 0.8)],
            [NodeWithScore(SimpleNamespace(node_id="support", metadata={"file_name": None}), 0.8)],
            [],
        ]
        expected = ["returns", "shipping", "billing", "support", None]
        questions = ["A", "B", "C", "D", "E"]
        self.assertEqual(
            to_cases(hits, expected, questions=questions, source_key="file_name"),
            [{"question": q, "expected": e, "actual": e} for q, e in zip(questions, expected)],
        )
        self.assertEqual(to_cases(hits, expected, questions=questions)[0]["actual"], "chunk-1")

    def test_source_key_rejects_malformed_metadata_and_ids(self):
        for metadata in ([], {"file_name": ""}, {"file_name": True}):
            with self.subTest(metadata=metadata), self.assertRaises(ValueError):
                hits = [[NodeWithScore(SimpleNamespace(node_id="chunk", metadata=metadata), 0.8)]]
                to_cases(hits, ["returns"], questions=["A"], source_key="file_name")
        with self.assertRaises(ValueError):
            to_cases([[]], [None], questions=["A"], source_key="")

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
