"""The installed command on ranked results, next to the first-result check it had before."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from memora_checks import record
from memora_checks.__main__ import main

HERE = Path(__file__).resolve().parent


class RankedCommand(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main([*map(str, args)])
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def test_ranked_demo_and_the_old_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "c.json"))
            record(a, {"q": ["x"]}, lambda q: ["x", "y"])
            record(b, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            code, out, _ = self.run_cli(a, b, "--k", "2", "--no-telemetry")
            self.assertEqual(code, 1)
            self.assertIn("WORSE q: lost x (rank 1 -> rank 3)", out)
            self.assertEqual(self.run_cli(a, b, "--k=3")[0], 0)
            code, _, err = self.run_cli(a, b)
            self.assertEqual(code, 2)
            self.assertIn("add --k", err)
            c.write_text(json.dumps([{"question": "q", "expected": "x", "actual": "x"}]))
            code, out, _ = self.run_cli(c, c, "--json")
            self.assertEqual((code, json.loads(out)["passed"]), (0, True))
            record(b, {"q": ["x"], "r": ["x"]}, lambda q: ["x"])
            self.assertIn("add --k", self.run_cli(b, b)[2])
        self.assertIn("1 worse, 1 better", self.run_cli("--demo")[1])

    def test_the_one_file_example_is_the_same_code(self):
        example = HERE.parent / "examples" / "ranked" / "ranked_diff.py"
        self.assertEqual(example.read_bytes(), (HERE / "memora_checks" / "ranked.py").read_bytes())

    def test_swapped_question_order_names_first_index_and_both_questions(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.json"
            candidate = Path(tmp) / "candidate.json"
            rows = [
                {"question": "q1", "expected": "n1", "actual": "n1"},
                {"question": "q2", "expected": "n2", "actual": "n2"},
                {"question": "q3", "expected": "n3", "actual": "n3"},
            ]
            baseline.write_text(json.dumps(rows), encoding="utf-8")
            candidate.write_text(json.dumps([rows[0], rows[2], rows[1]]), encoding="utf-8")
            code, _, err = self.run_cli(baseline, candidate, "--no-telemetry")
            self.assertEqual(code, 2)
            self.assertIn("index 1", err)
            self.assertIn("q2", err)
            self.assertIn("q3", err)


if __name__ == "__main__":
    unittest.main()
