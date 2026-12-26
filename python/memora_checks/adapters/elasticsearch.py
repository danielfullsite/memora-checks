# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from Elasticsearch or OpenSearch results."""

from .. import _rows


def _get(value: object, key: str) -> object:
    # Only [...]: the Elasticsearch client returns an ObjectApiResponse, which is not a Mapping.
    try:
        return value[key]
    except (KeyError, IndexError, TypeError):
        return None


def _refuse_partial(response: object) -> None:
    # Both searches still answer with HTTP 200, and the best hit can be among the missing ones.
    if _get(response, "timed_out") is True:
        raise ValueError(
            "An Elasticsearch or OpenSearch search timed out, so its hits may be incomplete. Run it again."
        )
    failed = _get(_get(response, "_shards"), "failed")
    if isinstance(failed, int) and failed > 0:
        raise ValueError(
            f"An Elasticsearch or OpenSearch search failed on {failed} shard(s), so its hits may be "
            "incomplete. Run it again."
        )


def _first_id(response: object) -> object:
    hits = _get(_get(response, "hits"), "hits")
    if not isinstance(hits, list):
        raise ValueError(
            "Expected Elasticsearch or OpenSearch responses with a list in hits.hits per query."
        )
    _refuse_partial(response)
    if not hits:
        return None

    value = _get(hits[0], "_id")
    if value is None:
        raise ValueError("The first Elasticsearch or OpenSearch hit needs an _id.")
    return value


def to_cases(
    responses: list[object],
    expected: list[str | int | None],
    *,
    questions: list[str],
) -> list[dict]:
    """Pair Elasticsearch or OpenSearch responses with expected IDs in query order.

    Pass one search response per query, as the client returned it. The first
    hit's ``_id`` is used and an empty ``hits`` list records ``None``. Use the
    original questions or stable labels in both runs so reordering is detected.
    A search that timed out or failed on some shards raises ``ValueError``.
    """
    if not isinstance(responses, list):
        raise ValueError("Expected a list of Elasticsearch or OpenSearch responses, one per query.")
    if not isinstance(expected, list) or len(expected) != len(responses):
        raise ValueError("Provide one expected ID or None per Elasticsearch or OpenSearch query.")
    if not isinstance(questions, list) or len(questions) != len(responses):
        raise ValueError("Provide one question per Elasticsearch or OpenSearch query.")

    cases = [
        {"question": question, "expected": label, "actual": _first_id(response)}
        for question, label, response in zip(questions, expected, responses, strict=True)
    ]
    return [
        {"question": row.question, "expected": row.expected, "actual": row.actual}
        for row in _rows(cases, observed=True)
    ]
