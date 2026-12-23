# SPDX-License-Identifier: Apache-2.0
"""Save what your retriever returns for each question. Copy to the root of your repository."""

import json
import sys

from memora_checks import record

from my_app import search  # change this line: import your own search function


def retrieve(question):
    # Return ranked source names. Use names that survive a rebuild, such as a file or URL.
    return [hit["source"] for hit in search(question, limit=10)]


with open("retrieval_questions.json", encoding="utf-8") as file:
    record(sys.argv[1], json.load(file), retrieve)
