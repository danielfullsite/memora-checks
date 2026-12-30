# SPDX-License-Identifier: Apache-2.0
import json
import unittest

from capture_pair import InvalidCapture, make_pair
from forbidden_ranks import report
from memora_dify.policy import evaluate


def row(q, retrieved, forbidden):
    return {"id": q, "relevant": ["new"], "forbidden": forbidden,
            "retrieved": retrieved, "abstain": False}


class ForbiddenRanksTest(unittest.TestCase):
    def check(self, rows, k, *, strict=False):
        before = json.dumps([{**r, "retrieved": ["new"]} for r in reversed(rows)])
        after = json.dumps(rows)
        result = report(before, after, k, require_known_sources=strict)
        self.assertEqual(result["decision"], evaluate(before, after, k, strict))
        return result

    def test_ranks_follow_candidate_order_including_repeated_hits_and_gaps(self):
        result = self.check([row("shipping", ["new", "z", None, "a", "z", "a"], ["a", "z"]),
                             row("hours", ["new", "z"], ["a"])], 5, strict=True)
        self.assertEqual(result["decision"]["verdict"], "BLOCK")
        self.assertEqual(result["decision"]["findings"][0]["null_positions"], [3])
        self.assertEqual(result["forbidden_ranks"], [
            {"id": "shipping", "source": "z", "rank": 2},
            {"id": "shipping", "source": "a", "rank": 4},
            {"id": "shipping", "source": "z", "rank": 5},
        ])

    def test_cutoff_and_exact_ids(self):
        result = self.check([row("q", ["new", "policy@10", "policy@1#x", "policy@1"],
                                 ["policy@1", "policy@1#*"])], 3)
        self.assertEqual(result["decision"]["verdict"], "PASS")
        self.assertEqual(result["forbidden_ranks"], [])

    def test_strict_unknown_is_not_a_forbidden_hit(self):
        result = self.check([row("q", ["new", None], ["old"])], 2, strict=True)
        self.assertEqual(result["decision"]["verdict"], "INVALID")
        self.assertEqual(result["decision"]["findings"][0]["null_positions"], [2])
        self.assertEqual(result["forbidden_ranks"], [])

    def test_malformed_candidate_keeps_the_policy_error(self):
        before = json.dumps([row("q", ["new"], ["old"])])
        self.assertEqual(report(before, "{", 2),
                         {"decision": evaluate(before, "{", 2), "forbidden_ranks": []})


class RevisionRuleTest(unittest.TestCase):
    def run_pair(self, hits, k=3, *, label="policy@1#*", strict=False, enabled=True):
        before = [row("a", ["new"], [label])]
        after = [row("a", hits, [label])]
        return report(json.dumps(before), json.dumps(after), k, require_known_sources=strict,
                      revision_rules=enabled)

    def test_opt_in_only_and_cannot_match_revision_ten(self):
        hits = ["new", "policy@1#returns", "policy@10#returns"]
        self.assertEqual(self.run_pair(hits, enabled=False)["decision"]["verdict"], "PASS")
        result = self.run_pair(hits)
        self.assertEqual(result["decision"]["verdict"], "BLOCK")
        self.assertEqual(result["forbidden_ranks"],
                         [{"id": "a", "source": "policy@1#returns", "rank": 2}])
        self.assertEqual(self.run_pair(["new", "policy@10#x"])["decision"]["verdict"], "PASS")
        self.assertEqual(self.run_pair(hits, k=1)["decision"]["verdict"], "PASS")

    def test_nulls_and_repeated_passages(self):
        result = self.run_pair(["new", None, "policy@1#y", "policy@1#y", "policy@1#b"],
                               k=5, strict=True)
        self.assertEqual(result["decision"]["findings"][0]["null_positions"], [2])
        self.assertEqual([h["rank"] for h in result["forbidden_ranks"]], [3, 4, 5])
        self.assertEqual(self.run_pair(["new", None], strict=True)["decision"]["verdict"],
                         "INVALID")

    def test_policy_is_frozen_across_reordered_captures(self):
        rule = ["policy@1#*"]
        a = row("a", ["new", "policy@1#x"], rule)
        b = row("b", ["new"], ["other@1#*"])
        result = report(json.dumps([a, b]), json.dumps([b, row("a", ["new"], rule)]),
                        2, revision_rules=True)
        self.assertEqual(result["decision"]["verdict"], "PASS")
        result = report(json.dumps([a]), json.dumps([row("a", ["new"], [])]),
                        2, revision_rules=True)
        self.assertEqual(result["decision"]["verdict"], "INVALID")

    def test_bad_rule_or_conflicting_label_stops_comparison(self):
        with self.assertRaises(ValueError):
            self.run_pair(["new"], label="#*")
        with self.assertRaises(ValueError):
            self.run_pair(["new"], enabled="false")
        labels = row("a", ["policy@1#current"], ["policy@1#*"])
        labels["relevant"] = ["policy@1#current"]
        raw = json.dumps([labels])
        with self.assertRaises(ValueError):
            report(raw, raw, 1, revision_rules=True)

    def test_expansion_cannot_bypass_size_or_capped_id_limits(self):
        result = self.run_pair(["policy@1#" + str(i) for i in range(100)])
        self.assertEqual(result["decision"]["verdict"], "INVALID")
        self.assertEqual(result["forbidden_ranks"], [])
        self.assertFalse(result["decision"]["allow_release"])


class RevisionEvidenceTest(unittest.TestCase):
    current, retired = "policy@2#main", "policy@1#returns"
    unknown, verified = "policy#returns", "policy@2#returns"
    neutral = "faq@1#hours"
    labels = {"id": "q", "relevant": [current], "abstain": False}

    def pair(self, before, after):
        # Freeze exact identities from reviewed indexing records before either run.
        policy = {"k": 3, "revision_ids": [self.current, self.retired, self.verified, self.neutral],
                  "cases": [{**self.labels, "forbidden": [self.retired]}]}

        def captured(second):
            hits = [{"metadata": {"memora_revision_id": source}}
                    for source in (self.current, second, self.neutral)]
            return [{"id": "q", "result": hits}]

        return make_pair(policy, captured(before), captured(after))

    def test_rank_flags_alone_cannot_verify_a_revision(self):
        def labeled(second):
            return json.dumps([{**self.labels, "forbidden": ["policy@1#*"],
                                "retrieved": [self.current, second, self.neutral]}])

        result = report(labeled(self.verified), labeled(self.unknown), 3,
                        revision_rules=True, require_known_sources=True)
        self.assertEqual(result["decision"]["verdict"], "PASS")
        self.assertEqual(result["forbidden_ranks"], [])

    def test_unverified_baseline_stops_even_after_a_fix(self):
        with self.assertRaises(InvalidCapture):
            self.pair(self.unknown, self.verified)

    def test_unverified_candidate_stops_before_scoring(self):
        with self.assertRaises(InvalidCapture):
            self.pair(self.verified, self.unknown)

    def test_retired_second_hit_blocks_release(self):
        stale = self.pair(self.verified, self.retired)
        self.assertEqual(stale["decision"]["verdict"], "BLOCK")
        self.assertFalse(stale["decision"]["allow_release"])
        result = report(stale["before_json"], stale["after_json"], stale["k"])
        self.assertEqual(result["forbidden_ranks"], [
            {"id": "q", "source": self.retired, "rank": 2},
        ])

    def test_verified_replacement_passes(self):
        fixed = self.pair(self.retired, self.verified)
        self.assertEqual(fixed["decision"]["verdict"], "PASS")
        self.assertTrue(fixed["decision"]["allow_release"])


if __name__ == "__main__":
    unittest.main()
