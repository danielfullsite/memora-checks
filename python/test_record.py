"""Regression tests for recording ranked source IDs."""
import json
import tempfile
import unittest
from pathlib import Path
from uuid import UUID

from memora_checks import record


class RecordTests(unittest.TestCase):
    def test_expected_text_is_one_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            record(path, {"invoice?": "billing"}, lambda _: ["billing", "faq"])
            self.assertEqual(json.loads(path.read_text()), {
                "id": "invoice?", "relevant": ["billing"], "retrieved": ["billing", "faq"],
            })

    def test_uuid_sources_are_saved_as_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            first, second = UUID(int=1), UUID(int=2)
            record(path, {"q": [first]}, lambda _: [second, first])
            self.assertEqual(json.loads(path.read_text()), {
                "id": "q", "relevant": [str(first)], "retrieved": [str(second), str(first)],
            })

    def test_invalid_retriever_output_names_question(self):
        invalid = ["billing", None, b"billing", {"id": "billing"}, [object()], [False], [1.5], [""], 42]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            for value in invalid:
                with self.subTest(value=value):
                    with self.assertRaisesRegex(ValueError, "invoice[?].*retrieved"):
                        record(path, {"invoice?": ["billing"]}, lambda _: value)
                    self.assertFalse(path.exists())

    def test_invalid_expected_sources_name_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            for value in ([None], [False], [object()], {"id": "x"}, b"x", [""]):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(ValueError, "invoice[?].*relevant"):
                        record(path, {"invoice?": value}, lambda _: ["x"])
                    self.assertFalse(path.exists())

    def test_preserves_text_integers_and_rank_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            record(path, {"q": ["billing", 0], "unlabeled": None, "empty": []},
                   lambda q: iter(["billing", None, 0]) if q == "q" else [])
            self.assertEqual([json.loads(line) for line in path.read_text().splitlines()], [
                {"id": "q", "relevant": ["billing", 0], "retrieved": ["billing", None, 0]},
                {"id": "unlabeled", "retrieved": []},
                {"id": "empty", "relevant": [], "retrieved": []},
            ])

    def test_invalid_second_question_does_not_replace_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            path.write_text("existing report")
            with self.assertRaisesRegex(ValueError, "second.*retrieved"):
                record(path, ["first", "second"], lambda q: ["x"] if q == "first" else "x")
            self.assertEqual(path.read_text(), "existing report")


if __name__ == "__main__":
    unittest.main()
