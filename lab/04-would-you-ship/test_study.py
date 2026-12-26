import csv
import io
from itertools import product, permutations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import compare
import study


def read(rows):
    return compare.review(io.StringIO(",".join(compare.HEADER) + "\n" + rows))


class StudyTests(unittest.TestCase):
    def test_high_score_and_critical_loss(self):
        with (study.ROOT / "example.csv").open() as stream:
            r = compare.review(stream)
        self.assertEqual((r["before_wins"], r["after_wins"]), (3, 4))
        self.assertEqual((r["gains"], r["losses"]), (3, 2))
        self.assertEqual((r["all_to_none"], r["none_to_all"]), (1, 1))
        self.assertEqual(r["critical_failure_rows"], [2, 3])
        self.assertTrue(r["review_required"])

    def test_critical_also_failed_before(self):
        r = read("a,t,0,0,1")
        self.assertEqual(r["declined"], 0)
        self.assertTrue(r["review_required"])

    def test_noncritical_decline(self):
        r = read("a,t,1,1,1\nb,t,1,0,0")
        self.assertTrue(r["review_required"])
        self.assertEqual(r["critical_failure_rows"], [])

    def test_paired_by_trial_not_file_order(self):
        rows = "b,2,1,1,0\na,1,1,1,1\na,2,0,1,1\nb,1,0,0,0"
        self.assertEqual(read(rows), read("\n".join(reversed(rows.splitlines()))))
        self.assertFalse(read(rows)["review_required"])

    def test_mixed_change_with_same_total(self):
        r = compare.compare({"one": (0, 1)}, {"one": (1, 0)})
        self.assertEqual((r["unchanged"], r["losses"], r["gains"]), (1, 1, 1))

    def test_invalid_matrix(self):
        for l, r in [({}, {}), ({1: [1]}, {2: [1]}), ({1: []}, {1: []}),
                     ({1: [1]}, {1: [1, 1]}), ({1: [1]}, {1: [True]})]:
            with self.assertRaises(ValueError):
                compare.compare(l, r)

    def test_incomplete_pairs_and_flags(self):
        for rows in ("", "a,0,1,1,0", "a,1,1,1,1\na,2,0,1,0", "a,1,1,1,1\na,1,1,0,1",
                     "a,1,1,1,1\nb,2,1,1,1", "a,1,,1,1", "a,1,0,2,1", "a,1,0,1,1,x",
                     "a,1,0,1,x", "a,1,0,1", "unknown task,1,0,1,1"):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read(rows)

    def test_cli_codes_and_private_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demo.csv"
            for data, code in (("1,1,1", 0), ("1,0,1", 1), ("?,1,1", 2)):
                path.write_text(",".join(compare.HEADER) + "\nprivate_alias,run," + data)
                proc = subprocess.run([sys.executable, str(study.ROOT / "compare.py"), str(path)],
                                      text=True, capture_output=True)
                self.assertEqual(proc.returncode, code)
                self.assertNotIn("private_alias", proc.stdout + proc.stderr)

    def test_all_possible_four_trial_pairings(self):
        for a, b in product(product((0, 1), repeat=4), repeat=2):
            matrix = {"test": {"A": {1: a}, "B": {1: b}}}
            row = dict(domain="test", before="A", after="B", losses=sum(x>y for x,y in zip(a,b)))
            result = study.sensitivity(matrix, [row])[0]
            losses = [sum(x>y for x,y in zip(a,c)) for c in permutations(b)]
            self.assertEqual((result["min_losses"], result["max_losses"]), (min(losses), max(losses)))

    def test_both_domains_and_exclusions(self):
        text = (study.ROOT / "successes.csv").read_text()
        data = study.parse(text)
        pairs = study.results(data)
        self.assertEqual(len(pairs), 12)
        self.assertEqual(sum(bool(r["all_to_none"]) for r in pairs), 7)
        stable = [r for r in pairs if "gpt-mini" not in {r["before"],r["after"]}]
        self.assertEqual((len(stable), sum(bool(r["all_to_none"]) for r in stable)), (6, 4))
        self.assertTrue(all(r["declined"] > 0 for r in pairs))
        for r in pairs:
            self.assertEqual(r["gains"]-r["losses"],r["after_wins"]-r["before_wins"])
            self.assertEqual(r["tasks"],r["improved"]+r["declined"]+r["unchanged"])
        for invalid in (text + text.splitlines()[1], "\n".join(text.splitlines()[:-1])):
            with self.assertRaises(ValueError):
                study.parse(invalid)

    def test_cases(self):
        rows = list(csv.DictReader((study.ROOT / "cases.csv").read_text().splitlines()))
        self.assertTrue(all(r["extra"] == r["missing"] == "0" for r in rows[:4]))
        self.assertEqual([(r["extra"], r["missing"]) for r in rows[4:]],
                         [("1","0"), ("0","1"), ("0","1"), ("1","0")])
        self.assertEqual([r["reward30"] for r in rows[4:]], list("0111"))
        self.assertEqual([r["stated_usd"] for r in rows[4:]], ["198","61","207","414"])

    def test_pinned_input(self):
        with tempfile.TemporaryDirectory() as folder:
            name = (study.ROOT / "inputs.sha256").read_text().splitlines()[0].split()[1]
            (Path(folder) / name).write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "Changed archive"):
                study.extract(Path(folder))


if __name__ == "__main__":
    unittest.main()
