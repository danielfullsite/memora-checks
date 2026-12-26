import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check import report

ROOT = Path(__file__).parent


class Checks(unittest.TestCase):
    def run_check(self, *args):
        return subprocess.run([sys.executable, "check.py", *args], cwd=ROOT, capture_output=True, text=True)

    def test_reindex(self):
        r = self.run_check("after.json", "--before", "before.json", "--k", "2")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout), dict(cases=4, k=2, passing=1, missing=1,
            stale=1, invalid_anchor=1, regressions=3, fixes=1,
            new_missing=1, resolved_missing=1, new_stale=1, resolved_stale=0,
            new_invalid_anchor=1, resolved_invalid_anchor=0, lost_evidence_cases=1))

    def test_counts_new_defect_on_already_failing_case(self):
        before = {"q": ({"current"}, {"retired"}, [], True)}
        after = {"q": ({"current"}, {"retired"}, ["retired"], True)}
        self.assertEqual(
            report(after, 1, before)["new_stale"], 1
        )
        self.assertEqual(
            report(after, 1, before)["regressions"], 0
        )

    def test_cutoff(self):
        self.assertEqual(json.loads(self.run_check("after.json", "--k", "1").stdout)["stale"], 0)

    def test_bad_input(self):
        self.assertEqual(self.run_check("after.json", "--k", "0").returncode, 2)

    def test_duplicate_json_keys_are_rejected_without_disclosing_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            for duplicate in (
                '"required":["a"],"retrieved":["a"],"retrieved":[]',
                '"required":["a"],"required":["b"],"retrieved":["a"]',
            ):
                path.write_text('[{"case":"private-id",' + duplicate + '}]', encoding="utf8")
                for args in ((str(path),), ("after.json", "--before", str(path))):
                    with self.subTest(duplicate=duplicate, args=args):
                        result = self.run_check(*args, "--k", "1")
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, "")
                        self.assertNotIn("private-id", result.stderr)

    def test_private(self):
        r = self.run_check("before.json", "--k", "2")
        self.assertNotIn("contract", r.stdout + r.stderr)
        self.assertEqual(json.loads(r.stdout)["passing"], 3)
