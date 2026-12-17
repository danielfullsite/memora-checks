# Memora Checks for Python

Catch newly incorrect memory lookups after changing an agent, even when overall accuracy improves. Python 3.10 or newer, no runtime dependencies. The check runs locally and requires no account.

[Source quickstart and feedback](https://github.com/danielfullsite/memora-checks#readme) · [Standalone GitHub Action](https://github.com/danielfullsite/memora-action)

## Why does RAG still retrieve outdated documents?

The current policy ranks first, but an obsolete revision reaches the model at rank two. Recall@2 is still 100%. [Compare your own ranked IDs locally](https://memora.services/rag-stale-documents?utm_source=pypi&utm_medium=referral&utm_campaign=stale_rag) · [Detector en español](https://memora.services/es/fuentes-obsoletas-rag?utm_source=pypi&utm_medium=referral&utm_campaign=stale_rag).

[Run the Python or Node.js example](https://github.com/danielfullsite/memora-checks/tree/main/examples/stale-rag) with a failing and a corrected fixture. Repeat after each reindex with LangChain or LlamaIndex. The example checks the top k results separately from the SDK’s first-result comparison.

## Install from PyPI

In an active Python virtual environment:

```sh
python -m pip install memora-checks==0.1.4
```

Check the [PyPI package](https://pypi.org/project/memora-checks/) and use `python -m memora_checks` for the CLI. The public source remains available for review.

## Check your retriever

```python
from memora_checks import check, collect

baseline = [
    {"question": "Where do I live?", "expected": "home", "actual": "home"},
    {"question": "What is my pet's name?", "expected": None, "actual": "guess"},
]

# Replace the dictionary lookup with your synchronous retrieval function.
first_notes = {"Where do I live?": "home"}
candidate = collect(baseline, first_notes.get)
report = check(baseline, candidate, max_regressions=0, min_accuracy=75)
print(report.passed, report.wins, report.losses)  # True 1 0
```

`collect(cases, callback)` validates every label before starting. It calls `callback(question)` once per row, in order, passing only the trimmed question. Return the first note ID or `None` for abstention. A callback exception propagates to the caller. The callback may contact your provider if you configure it to do so. Each returned row includes the question, optional category, expected ID and new actual ID. Treat this data as sensitive.

## Input format

Pass a JSON array or an object containing a `cases` array. Use the corresponding parsed Python values in the SDK. Both runs must contain 1–100,000 cases in the same order.

```json
[
  {"question": "Where do I live?", "category": "profile", "expected": "home", "actual": "home"},
  {"question": "Who is my manager?", "category": "work", "expected": null, "actual": null}
]
```

- Every question must be nonempty and unique within its optional category. The two runs must match on question, category and expected ID. Surrounding whitespace is trimmed and case is preserved.
- `expected` is the correct note ID. `actual` is the first returned ID. Each can be a nonempty string, a safe integer from −(2⁵³−1) through 2⁵³−1, or JSON `null`. Integer 7 matches string `"7"`. String `"07"` remains distinct.
- Both ID fields are required by `check`. For `collect`, `actual` is optional and ignored. Use stable IDs across providers or map them to shared labels before running the comparison.

## Command line and CI

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --min-accuracy 75 --json
```

Use regular UTF-8 JSON files up to 64 MiB each. Supply each threshold at most once. For GitHub summaries, use a writable file separate from both inputs.

Exit status **0** means both thresholds passed, **1** means at least one failed, and **2** indicates invalid input, arguments or file access. The CLI prints an aggregate summary on pass or failure. `--json` writes machine-readable counts and metrics. `--github-summary` also appends Markdown to the path in `GITHUB_STEP_SUMMARY`, which GitHub Actions supplies.

The GitHub summary includes a **Review counts in Memora** link. Its URL fragment contains only the total, baseline and candidate correct counts, wins, losses and both thresholds. Anyone can edit these numbers, so use the CI job result to verify the outcome. The CLI makes no network requests. Opening the link loads the web app in your browser.

For CI, use the reviewed local source on the runner and generate your own candidate. Run the command above with the package on Python's import path.

## Interpret the result

`report.passed` requires both inclusive integer limits. `max_regressions` ranges from 0 to 100,000 and defaults to 0. `min_accuracy` ranges from 0 to 100 percent and defaults to 0. Tests compare exact counts before rounding.

- `wins` counts newly correct rows. `losses` counts newly incorrect rows. `unchanged` includes cases where both runs returned different wrong IDs.
- `hits` counts correctly retrieved notes, `rejected` counts correct abstentions, and `correct` sums the two. The same counts for the earlier run use a `baseline_` prefix. Denominators are `answerable` and `total - answerable`.
- `accuracy`, `baseline_accuracy` and `delta` are fractions. Multiply `delta` by 100 for the change in percentage points.
- `p_value` is the two-sided exact McNemar probability computed over discordant pairs. It is 1 without changes. Extreme tails can underflow to zero. Interpret it cautiously for related cases. It does not affect the thresholds.

`report.to_dict()`, stdout and the GitHub summary omit questions, categories and note IDs. A correct ID tests retrieval only. Evaluating the text of a generated answer requires a separate check.

## Develop

Run the [root synthetic example](https://github.com/danielfullsite/memora-checks#readme) with the installed CLI. To build from source, run `python -m pip wheel . --no-deps --wheel-dir dist` from the repository's `python` directory.

## License

This standalone distribution is licensed under Apache-2.0; see LICENSE and NOTICE. Hosted Memora services and proprietary modules are not included.
