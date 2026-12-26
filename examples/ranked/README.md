# Which questions did my last change break?

You changed the embedding model, the chunking, the reranker or a document. The average looks the same. This script tells you which questions lost their source. One Python 3.10+ file, no install, no account, no network calls. Prefer a package? `python -m pip install memora-checks` has the same comparison and a [LangChain recorder](../../python/README.md#langchain).

## See it work first

```sh
curl -O https://raw.githubusercontent.com/danielfullsite/memora-checks/main/examples/ranked/ranked_diff.py
python ranked_diff.py --demo
```

It compares two made-up runs with `--k 2`. The average did not move, and one question broke:

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

## Try it on your own retriever

Five questions are enough to start. Keep [ranked_diff.py](ranked_diff.py) next to your code. Write down a few questions and the source each one should find, and pass a function that returns ranked source IDs.

```python
from ranked_diff import record

cases = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}

def retrieve(question):
    return [hit.id for hit in my_index.search(question, limit=10)]  # your code

record("before.jsonl", cases, retrieve)
```

No expected sources yet? Pass a list of questions in place of the dictionary. You then see which questions changed their results, without a verdict.

Make your change, save the run again as `after.jsonl`, and compare. Set `--k` to the number of results that reach your model.

```sh
python ranked_diff.py before.jsonl after.jsonl --k 5
```

Exit code 0 means no question got worse, 1 means at least one did, 2 means the files cannot be compared. `lower` lists sources that are still inside `--k` but fell in the ranking. They are shown, and they do not fail the check. Allow a few losses with `--max-lost`, or add `--json` for CI.

If the baseline run is already committed, you do not need a separate `before.jsonl`: compare the working file against itself as it was at another git ref with `python ranked_diff.py --baseline-from-git HEAD~1 results.jsonl --k 5` (the packaged CLI accepts the same flag). The baseline is read with `git show`, so nothing extra needs to be checked in.

## Keep it for your next change

- **Stop a bad change before it ships:** save `before.jsonl` once, create `after.jsonl` in each build, and run the same command there. The build fails when a question loses its source.
- **Check every pull request:** copy the [GitHub Actions example](../github-actions/). It runs both sides for you, so there is no baseline to save.
- **See both runs side by side:** paste the two files into the [RAG Regression Checker](https://memora.services/rag-regression-checker#first-run) and set the same top k.
- **Prefer a ready-made GitHub step?** The [Memora release gate](https://github.com/danielfullsite/memora-action#rag-regression-checker--ranked-retrieval) reads the same two files.

The browser page and the GitHub step are stricter: they also fail when the first correct source moves down inside the top k. They need an expected source for every question, so leave out `abstain` lines there.

Did it find a broken question, or did you get stuck? [Tell us in four lines](https://github.com/danielfullsite/memora-checks/issues/new?title=I%20tried%20ranked_diff.py&body=Framework%20or%20vector%20store%3A%0ANumber%20of%20questions%3A%0ADid%20it%20name%20a%20question%20that%20broke%3F%20%28yes%20/%20no%20/%20could%20not%20run%20it%29%3A%0AWhat%20got%20in%20the%20way%2C%20or%20what%20was%20missing%3A%0A%0APlease%20leave%20out%20private%20questions%2C%20documents%20and%20source%20IDs.).

## Already have a benchmark log?

Any language works. Write one JSON object per line:

```json
{"id": "q1", "relevant": ["returns-v2"], "retrieved": ["returns-v2", "faq"]}
```

`expected` or `evidence` is accepted in place of `relevant`, `ranked` in place of `retrieved`, and `kind` in place of `group`. If a line has an `event` field, only `"event": "question"` lines are read. Lines with an empty list of expected sources are counted as skipped. Lines that leave the field out show what changed, without a verdict.

Two fields are optional. `"group": "policies"` adds a count per group, so you can see whether one part of your documents was hit. `"abstain": true` marks a question that should return nothing, and it gets worse if a source comes back. A JSON `null` in `retrieved` (or `ranked`) represents a known empty rank slot, not a source; it retains its rank position. A missing or incomplete capture is not evidence of abstention.

## Limits

It checks source IDs, not the wording of an answer. Keep the questions, the expected sources and `--k` the same in both runs, and use IDs that stay stable when you rebuild the index. The output prints question IDs and source IDs, so keep it private if they are sensitive.

Run the tests with `python -m unittest` in this folder. The [four shared cases](shared-paired-cases/) show each kind of change with its expected result.

---

**En español:** guarda una corrida antes y otra después de tu cambio, y el script te dice qué preguntas perdieron su fuente. No sube nada ni pide cuenta.

[`report.html`](report.html) is the `--format html` output for the built-in `--demo` data, regenerated with `memora-checks --demo --format html --output examples/ranked/report.html`. [Open it in the browser.](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/ranked/report.html)
