# Memora Checks: RAG regression testing for Python

You changed the embedding model, the chunking, the reranker or a document. The average looks the same, but some questions that worked yesterday now miss their source. Memora Checks compares both runs question by question and names the ones that broke.

Python 3.10 or newer, no runtime dependencies, no account, no model key. Your data stays on your machine.

## See it work

```sh
python -m pip install memora-checks==0.1.7
memora-checks --demo
```

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

## Compare two versions of your retriever

```python
from memora_checks import record

questions = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}
record("before.jsonl", questions, lambda q: [hit.id for hit in my_index.search(q, limit=10)])
```

Make your change, save `after.jsonl` the same way, and compare. Set `--k` to the number of results that reach your model.

```sh
memora-checks before.jsonl after.jsonl --k 5
```

No expected sources yet? Pass a list of questions in place of the dictionary. You then see which questions changed their results, without a verdict.

## LangChain

Record what your chain retrieves, without changing it:

```sh
python -m pip install "memora-checks[langchain]"
```

```python
from memora_checks.langchain import RetrievalRecorder

recorder = RetrievalRecorder("before.jsonl", relevant=questions)
for question in questions:
    chain.invoke(question, config={"callbacks": [recorder]})
```

- `relevant` is optional, as above.
- A document is named by `metadata["source"]`, and by its `id` when there is no source. Pass `source_id=lambda doc: ...` to use another field. Pick one that stays the same when you rebuild the index.
- Does your app rewrite the question first? Add `"metadata": {"question_id": "refund"}` to `config` and use that name in `relevant`.
- One retrieval per question. An agent that searches several times for one question needs `record` and your own list of IDs.
- When one retriever calls others, only the final list is saved. Calls that skip the retriever, such as `similarity_search`, are not seen by LangChain callbacks.

## Stop a bad change in CI

Save `before.jsonl` once. In each build, create `after.jsonl` and run the same command. It exits with 1 when a question loses its source, 0 when none does, and 2 when the files cannot be compared. Allow a few with `--max-lost`, or add `--json`. The output prints your questions and source IDs, so keep the log private if they are sensitive.

[Side by side in the browser](https://memora.services/rag-regression-checker?utm_source=pypi&utm_medium=referral) · [Find outdated documents that still rank](https://memora.services/rag-stale-documents?utm_source=pypi&utm_medium=referral&utm_campaign=stale_rag) · [En español](https://memora.services/es/detector-regresiones-rag?utm_source=pypi&utm_medium=referral) · [GitHub Action](https://github.com/danielfullsite/memora-action)

Did it find a broken question, or did you get stuck? [Tell us in four lines](https://github.com/danielfullsite/memora-checks/issues/new?title=I%20tried%20memora-checks&body=Framework%20or%20vector%20store%3A%0ANumber%20of%20questions%3A%0ADid%20it%20name%20a%20question%20that%20broke%3F%20%28yes%20/%20no%20/%20could%20not%20run%20it%29%3A%0AWhat%20got%20in%20the%20way%2C%20or%20what%20was%20missing%3A%0A%0APlease%20leave%20out%20private%20questions%2C%20documents%20and%20source%20IDs.).

The rest of this page covers the first-result check, which also scores questions that should return nothing.

## Check only the first result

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

## CLI privacy / Privacidad del CLI

Checks 0.1.7 does not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.

Checks 0.1.7 no transmite datos de uso ni crea un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.
