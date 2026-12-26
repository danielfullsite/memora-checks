"""Check the published study and compare formulas with enumerated subsets."""

import contextlib
from fractions import Fraction
import io
from itertools import combinations
from math import comb
import unittest
import zipfile

import study


class Sampling(unittest.TestCase):
    def test_exhaustive_partition(self):
        for total in range(1, 9):
            for losses in range(total + 1):
                for gains in range(total - losses + 1):
                    pool = [-1] * losses + [1] * gains + [0] * (total - losses - gains)
                    for size in range(total + 1):
                        bins = [0, 0, 0]
                        for sample in combinations(pool, size):
                            group = 0 if -1 not in sample else 1 if sum(sample) >= 0 else 2
                            bins[group] += 1
                        expected = tuple(Fraction(i, comb(total, size)) for i in bins)
                        self.assertEqual(study.outcomes(total, losses, gains, size), expected)

    def test_extremes(self):
        self.assertIsNone(study.minimum(80, 0))
        self.assertEqual(study.minimum(20, 1), 19)
        self.assertEqual(study.minimum(100000, 1), 95000)
        self.assertEqual(study.minimum(300, 300), 1)
        self.assertEqual(study.miss(300, 0, 300), 1)
        self.assertEqual(study.miss(300, 8, 293), 0)
        self.assertEqual(study.miss(300, 8, 0), 1)

    def test_reject_invalid_designs(self):
        for args in [(0, 0, 0), (3, 1, 4), (8, 9, 1), (2, -1, 0), (1, 1, -1)]:
            with self.assertRaises(ValueError):
                study.miss(*args)
        with self.assertRaises(ValueError):
            study.outcomes(5, 4, 2, 1)

    def test_finite_population(self):
        # Same 8/300 loss rate, different fractions of the finite pool sampled.
        self.assertEqual([study.minimum(300 * i, 8 * i) for i in (1, 10, 100)], [93, 109, 111])


class PublicCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = study.report()

    def test_headlines(self):
        rows = {(r["model"], r["corpus"], r["k"]): r for r in self.rows}
        self.assertEqual(len(rows), 100)
        for key, expected in [
            (("lancedb", "squad", 5), (300, 8, 12, "57.193668", "20.172048", 93, 86)),
            (("mpnet", "all", 3), (3672, 318, 367, "16.258078", "49.540592", 33, 15)),
            (("l6_fp32", "all", 3), (3672, 102, 87, "56.841628", "12.871430", 105, 48)),
        ]:
            self.assertEqual(tuple(rows[key][c] for c in (
                "n", "lost", "gained", "miss20_pct", "masked20_pct", "all_min95", "prior_min95")), expected)

    def test_minimum_is_exact(self):
        for r in self.rows:
            for kind, pool in (("all", r["n"]), ("prior", r["before"])):
                target = r[kind + "_min95"]
                self.assertGreater(20 * comb(pool - r["lost"], target - 1), comb(pool, target - 1))
                self.assertLessEqual(20 * comb(pool - r["lost"], target), comb(pool, target))

    def test_archive(self):
        with contextlib.redirect_stdout(io.StringIO()):
            study.replay()
        with zipfile.ZipFile(study.HERE / "memora-lab-02.zip") as archive:
            self.assertEqual(sorted(archive.namelist()), ["calculator.html", "outcomes.svg", "results.csv"])
            for path in archive.namelist():
                self.assertEqual(archive.read(path).decode(), (study.HERE / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
