# SPDX-License-Identifier: Apache-2.0
"""Save what your retriever returns for each question. Copy to the root of your repository."""

import argparse
import json

from memora_checks import record

from my_app import search  # change this line: import your own search function


def retrieve(question):
    # Return ranked source names. Use names that survive a rebuild, such as a file or URL.
    return [hit["source"] for hit in search(question, limit=10)]


def source_id(value):
    # The ranked CLI normalizes integer source IDs to text.
    if type(value) is int or (isinstance(value, str) and value):
        return str(value)
    raise ValueError("Use nonempty source names or integer IDs.")


def record_aliases(path, questions):
    """Keep ranks, but leave question text and source names out of CI reports."""
    # Both checkouts receive the very same ordered question file from the PR.
    if not isinstance(questions, dict):
        raise ValueError("Provide a mapping of questions to expected source lists.")
    names = {f"Q{i}": question for i, question in enumerate(questions, 1)}
    sources = {}
    for key, question in names.items():
        expected = questions[question]
        if not isinstance(expected, list) or not expected:
            raise ValueError(f"{key} needs a nonempty list of expected source names.")
        sources[key] = {source_id(name): f"S{i}" for i, name in enumerate(expected, 1)}

    def ranked_aliases(key):
        # Keep even irrelevant results in place so the cutoff and rank stay identical.
        return [sources[key].get(source_id(hit), "other") for hit in retrieve(names[key])]

    record(path, {key: list(ids.values()) for key, ids in sources.items()}, ranked_aliases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    parser.add_argument("--aliases", action="store_true", help="use question and source numbers in CI")
    args = parser.parse_args()
    with open("retrieval_questions.json", encoding="utf-8") as file:
        questions = json.load(file)
    if args.aliases:
        record_aliases(args.output, questions)
    else:
        record(args.output, questions, retrieve)
