# SPDX-License-Identifier: Apache-2.0
import unittest

from review_delta import review, sample


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.base = sample([])

    def test_growth_and_repeat(self):
        runs = [sample(keys) for keys in (["returns"], ["returns", "shipping"],
                                          list(self.base), list(self.base))]
        lines, blocked = review(self.base, runs, 2)
        self.assertFalse(blocked)
        self.assertEqual(lines[-1], "Run 4 | Recall@2 1.0000 | 0 new, 3 lower | PASS")
        self.assertEqual(lines.count("  Lower ranks grew twice: 1 -> 2 -> 3"), 1)
        self.assertEqual(sum("returns" in line for line in lines), 1)

    def test_swaps_and_reappearances(self):
        runs = [sample([key]) for key in ("returns", "warranty", "returns")]
        lines, _ = review(self.base, runs, 2)
        self.assertEqual(lines.count('  New rank drops: ["returns"]'), 2)
        self.assertTrue(all("1 new, 1 lower" in line for line in lines[::2]))
        self.assertFalse(any("grew" in line for line in lines))

    def test_loss_always_prints_and_only_latest_blocks(self):
        missing = sample(["shipping"])
        lines, blocked = review(self.base, [missing, missing], 1)
        self.assertTrue(blocked)
        self.assertEqual(lines.count('  Lost from top k: ["shipping"]'), 2)
        self.assertFalse(review(self.base, [missing, self.base], 1)[1])

    def test_gain_does_not_cancel_a_loss(self):
        lines, blocked = review(sample(["shipping"]), [sample(["returns"])], 1)
        self.assertTrue(blocked)
        self.assertIn('  Lost from top k: ["returns"]', lines)
        self.assertIn("0.6667", lines[0])

    def test_reject_incomparable_or_empty_runs(self):
        for bad in ({}, {"returns": self.base["returns"]},
                    {**self.base, "returns": (["different"], [], False, None)}):
            with self.assertRaises(ValueError):
                review(self.base, [bad], 2)
        with self.assertRaises(ValueError):
            review(self.base, [], 2)
        with self.assertRaises(ValueError):
            review(self.base, [self.base], 0)

    def test_one_label_required(self):
        for targets in (None, [], ["a", "b"]):
            ref = {"q": (targets, ["a"], False, None)}
            with self.assertRaises(ValueError):
                review(ref, [ref], 2)


if __name__ == "__main__":
    unittest.main()
