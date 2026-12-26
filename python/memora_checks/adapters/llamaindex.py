# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from LlamaIndex NodeWithScore results."""

from .. import _rows


def _first_id(hits: object) -> object:
    if not isinstance(hits, list):
        raise ValueError("Expected a list of LlamaIndex hits for each query.")
    if not hits:
        return None

    node = getattr(hits[0], "node", None)
    value = getattr(node, "node_id", None)
    if value is None:
        raise ValueError("The first LlamaIndex hit needs a node ID.")
    return value


def to_cases(
    result: list[object],
    expected: list[str | int | None],
    *,
    questions: list[str],
) -> list[dict]:
    """Pair LlamaIndex hit lists with expected IDs in query order.

    Pass one list of NodeWithScore objects per query. The first hit's
    node.node_id supplies the actual ID and an empty list supplies
    None. Use the same questions or stable labels in both runs.
    No LlamaIndex dependency is required.
    """
    if not isinstance(result, list):
        raise ValueError("Expected a list of LlamaIndex results, one per query.")
    if not isinstance(expected, list) or len(expected) != len(result):
        raise ValueError("Provide one expected ID or None per query.")
    if not isinstance(questions, list) or len(questions) != len(result):
        raise ValueError("Provide one question per query.")

    cases = [
        {"question": question, "expected": label, "actual": _first_id(hits)}
        for question, label, hits in zip(questions, expected, result, strict=True)
    ]
    return [
        {"question": row.question, "expected": row.expected, "actual": row.actual}
        for row in _rows(cases, observed=True)
    ]
