"""Check the shared paired cases with the standalone script."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "shared-paired-cases"


def compare(before, after):
    return subprocess.run(
        [sys.executable, str(HERE / "ranked_diff.py"), str(CASES / before), str(CASES / after),
         "--k", "3", "--json"],
        capture_output=True, text=True)


class SharedPairedCasesTest(unittest.TestCase):
    def test_names_each_change(self):
        run = compare("before.jsonl", "after.jsonl")
        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual((report["scored"], report["recall_before"], report["recall_after"]),
                         (4, 1.0, 0.625))
        self.assertEqual({row["id"]: row["lost"] for row in report["worse"]}, {
            "partial-loss": [{"source": "b", "before": 2, "after": None}],
            "empty-answerable": [{"source": "a", "before": 1, "after": None}]})
        self.assertEqual({row["id"]: row["lower"] for row in report["lower"]}, {
            "rank-only": [{"source": "a", "before": 1, "after": 2}]})
        self.assertEqual((report["better"], report["mixed"]), ([], []))

    def test_same_run_passes(self):
        run = compare("before.jsonl", "before.jsonl")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["worse"], [])


if __name__ == "__main__":
    unittest.main()
