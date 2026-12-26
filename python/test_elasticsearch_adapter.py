# SPDX-License-Identifier: Apache-2.0
import unittest

from memora_checks.adapters.elasticsearch import to_cases

NAMES = "Elasticsearch or OpenSearch"


def response(*ids):
    hits = [{"_id": id_, "_score": 1.2, "_source": {"title": "Synthetic"}} for id_ in ids]
    return {"hits": {"total": {"value": len(hits)}, "hits": hits}}


class OnlyBrackets:
    """Like the client's ObjectApiResponse, this is not a Mapping. It has no get() either."""

    def __init__(self, body):
        self._body = body

    def __getitem__(self, key):
        return self._body[key]


class ElasticsearchAdapterTest(unittest.TestCase):
    def test_keeps_the_first_hit_in_query_order(self):
        self.assertEqual(
            to_cases(
                [response("shipping", "returns"), response("contact")],
                ["returns", "contact"],
                questions=["First", "Second"],
            ),
            [
                {"question": "First", "expected": "returns", "actual": "shipping"},
                {"question": "Second", "expected": "contact", "actual": "contact"},
            ],
        )

    def test_empty_hits_record_an_abstention(self):
        self.assertEqual(
            to_cases([response()], [None], questions=["First"]),
            [{"question": "First", "expected": None, "actual": None}],
        )

    def test_reads_a_response_that_only_supports_brackets(self):
        self.assertEqual(
            to_cases(
                [OnlyBrackets(response("returns")), OnlyBrackets(response())],
                ["returns", None],
                questions=["First", "Second"],
            ),
            [
                {"question": "First", "expected": "returns", "actual": "returns"},
                {"question": "Second", "expected": None, "actual": None},
            ],
        )

    def test_rejects_a_response_without_hits(self):
        # The last one is a list of hits, as the other adapters accept it.
        for bad in ({}, OnlyBrackets({}), {"hits": {}}, {"hits": {"hits": None}}, None, "hits", [{"_id": "returns"}]):
            with self.subTest(response=bad), self.assertRaisesRegex(ValueError, f"{NAMES} responses with a list"):
                to_cases([bad], ["returns"], questions=["First"])

    def test_rejects_a_first_hit_without_an_id(self):
        for hit in ({"_score": 1.2}, {"_id": None}, None):
            with self.subTest(hit=hit), self.assertRaisesRegex(ValueError, f"{NAMES} hit needs an _id"):
                to_cases([{"hits": {"hits": [hit]}}], ["returns"], questions=["First"])

    def test_rejects_a_search_that_timed_out(self):
        for hits in ((), ("returns",)):
            partial = {**response(*hits), "timed_out": True}
            for bad in (partial, OnlyBrackets(partial)):
                with self.subTest(hits=hits, response=bad), self.assertRaisesRegex(ValueError, f"{NAMES} search timed out"):
                    to_cases([bad], ["returns"], questions=["First"])

    def test_rejects_a_search_with_failed_shards(self):
        for hits in ((), ("returns",)):
            partial = {**response(*hits), "_shards": {"total": 5, "successful": 3, "skipped": 0, "failed": 2}}
            with self.subTest(hits=hits), self.assertRaisesRegex(ValueError, f"{NAMES} search failed on 2 shard"):
                to_cases([partial], ["returns"], questions=["First"])

    def test_accepts_a_complete_search_with_skipped_shards(self):
        complete = {
            **response("returns"),
            "timed_out": False,
            "_shards": {"total": 5, "successful": 5, "skipped": 4, "failed": 0},
        }
        self.assertEqual(
            to_cases([complete], ["returns"], questions=["First"]),
            [{"question": "First", "expected": "returns", "actual": "returns"}],
        )

    def test_rejects_mismatched_lengths_and_a_single_response(self):
        with self.assertRaisesRegex(ValueError, f"one expected ID or None per {NAMES}"):
            to_cases([response()], [], questions=["First"])
        with self.assertRaisesRegex(ValueError, f"one question per {NAMES}"):
            to_cases([response()], [None], questions=["First", "Second"])
        with self.assertRaisesRegex(ValueError, f"a list of {NAMES} responses"):
            to_cases(response(), [None], questions=["First"])


if __name__ == "__main__":
    unittest.main()
