[En español](README.es.md)

# Memora Checks: RAG regression testing for Python

You changed the embedding model, the chunking, the reranker or a document. The average looks the same, but some questions that worked yesterday now miss their source. Memora Checks compares both runs question by question and names the ones that broke.

Python 3.10 or newer, no runtime dependencies, no account, no model key. Your data stays on your machine.

## See it work

```sh
python -m pip install memora-checks==0.1.16
memora-checks --demo
```

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

## Set it up in your own repository

Run this once, from the folder where your app runs and in the same environment, so it can import your code:

```sh
python -m pip install memora-checks==0.1.16
memora-checks init
```

With uv: `uv run --with memora-checks==0.1.16 memora-checks init`

It reads your code without running it, lists the functions that look like your search and asks which one answers your users. Without a terminal it stops there: name it with `--search module:function`. Then it calls that function, up to 70 times for the default 12 questions, and writes four files. It never replaces one that exists:

- `retrieval-check/search.py`: how the check calls your search. Yours to edit.
- `retrieval-check/questions.json`: **draft** questions, from an evaluation file you already have, from the headings of your documents, or the ones you give with `--ask`. Nobody has checked them. Read each one and remove its `"draft"` line when it is right.
- `retrieval-check/baseline.jsonl`: what your search finds today.
- `.github/workflows/retrieval-check.yml`: runs `memora-checks run` on every change. It is written only after the check works in a clean copy with nothing but the files that git keeps.

From then on every pull request names the questions that lost their source. A draft is named and does not fail the check. A question you checked does. When the change is meant, save the new results with `memora-checks run --accept`.

- **TypeScript or JavaScript:** use the [npm package](../javascript/README.md#set-it-up-in-your-own-project).
- **It picked the wrong function, or none:** choose another from the list, or name yours with `memora-checks init --search my_app.rag:search`
- **Your index is not in git:** `memora-checks init --build "python ingest.py"`
- **Your search needs a key:** the workflow lists the names to add as repository secrets. It never writes the values. Each run asks every question once, so a paid model is billed for that many calls. Keys are hidden from the messages it prints, as far as it can recognise them.
- **What gets committed:** your questions and the names of your sources, which anyone can read in a public repository. If your search returns text without a source, its first words are saved too.
- **Your index lives in a database on your machine:** `memora-checks run` works there, but GitHub cannot reach it. Point the check at a small hosted copy.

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

Is your results file already in git? Compare it with itself at another commit, and keep no second file:

```sh
memora-checks --baseline-from-git HEAD~1 results.jsonl --k 5
```

No expected sources yet? Pass a list of questions in place of the dictionary. You then see which questions changed their results, without a verdict.

### Your own result file

Already saving results per question? Name your fields and skip the conversion. JSON Lines and JSON files both work, and dots reach inside.

```sh
memora-checks before.json after.json --k 5 \
  --fields rows=results,id=query_id,relevant=gold,retrieved=hits.ids \
  --same dataset,index
```

`--same` stops with exit 2 when the two files say they used different data, index or settings. In JSON Lines, write them once in a line such as `{"event": "run", "index": "2026-12"}`.

If you only save whether each question was a hit, use `hit` and leave out `--k`: `--fields rows=per_query,id=query_id,hit=hit_at_5`.

### A search that does not always return the same

Put several runs of each version in two folders:

```sh
memora-checks runs/before runs/after --k 5
```

A question counts as worse only when every run before had its source and no run after does. What moves between runs of the same version is listed apart.

### Report without blocking

`--report-only` always exits 0 unless the files cannot be compared. `--github-summary` also writes the list to the summary page of a GitHub Actions job.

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

## Questions from what people really asked

```bash
memora-checks seed queries.jsonl --count 10 --out questions.txt
memora-checks init --questions questions.txt
```

Reads a query log (JSON Lines, a JSON list, CSV with a header, or one question per line; `--field` names the key or column) and picks the questions worth checking: the most asked first, asked at least twice (`--min-asked 1` keeps the rest), at most two that start with the same two words, nothing shorter than five characters. Lines that hold one of these are dropped before they are counted: an e-mail address, a phone number, a run of six or more digits, a URL with a query string, an IBAN, a pasted key or password. Names of people are not detected. No model is involved and the log never leaves your machine; read the picked lines and take out any name before `init` asks your search about them.

## Several candidates against one baseline

```bash
memora-checks base.jsonl --against l12.jsonl bge.jsonl mpnet.jsonl --k 5 --labels L12,bge-small,mpnet
```

One table, one row per candidate (recall before and after, worse, better, mixed, lower), then the questions that got worse in every candidate, then each candidate's own list. Exit code 1 if any candidate exceeds `--max-lost`. `--format csv` gives the table; `--format html --output report.html` gives the table followed by a full side-by-side page per candidate; `--json` gives every result under `candidates`.

## A report you can open

```bash
memora-checks before.jsonl after.jsonl --k 5 --format html --output report.html
```

One file, no scripts, no network: counts, every question that changed with both top-k lists side by side (relevant sources highlighted, sources that left the top k struck through), and a table of every question with the rank of its first relevant source before and after. `--output` also works with `text` and `csv`.

## Inside pytest

Installing `memora-checks` registers a pytest plugin. Two fixtures; the failure message is the report above.

```python
def test_reindex_kept_every_source(retrieval_check):
    retrieval_check("before.jsonl", "after.jsonl", k=5)          # individual ranked-result files

def test_repeated_runs(retrieval_check):
    retrieval_check("runs/before", "runs/after", k=5)            # folders of JSON/JSONL runs

def test_new_embedding_model(retrieval_compare):
    retrieval_compare(old_search, new_search, questions, k=5)    # two callables, asked here
```

`k` can also come from `pytest --memora-k 5`; `max_lost=` or `--memora-max-lost` allows a few. Both fixtures return the same dict as `--json`, so a test can assert on `result["worse"]` directly.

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

### Export first results from pgvector

Pass one `cursor.fetchall()` list per query, with the rows in similarity order. Select `id`
as the first column for tuple rows or name the column `id` for dictionary rows. The adapter
uses the first row's ID and records an empty list as `None`.

```python
import json
from pathlib import Path
from memora_checks.adapters.pgvector import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
rows = [[("returns", 0.1), ("shipping", 0.2)], []]  # Synthetic pgvector query results
cases = to_cases(rows, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

### Export first results from Qdrant

Pass one list of `ScoredPoint`-like dictionaries per query (for example `response.points` from `query_points`, or the list returned by `search`), plus one expected ID and one original question or stable label per query. Each point needs an `id`. The adapter reads only that ID from the first point and records an empty list as `None`.

```python
import json
from pathlib import Path
from memora_checks.adapters.qdrant import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
results = [
    [{"id": "shipping", "score": 0.91}, {"id": "returns", "score": 0.82}],
    [],
]  # Synthetic Qdrant hit lists, one per query
cases = to_cases(results, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

### Export first results from Chroma

Pass the dictionary returned by `collection.query(...)`, one expected ID per query,
and the original questions or stable labels.
The adapter reads only `ids`. It uses the first hit in each list and records an empty list as `None`.

```python
import json
from pathlib import Path
from memora_checks.adapters.chroma import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
result = {"ids": [["returns", "shipping"], []]}  # Synthetic collection.query result
cases = to_cases(result, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

### Export first results from Weaviate

For each `collection.query.near_text(...)` call, turn its `response.objects` into a list of
plain dictionaries with `uuid` and `properties`. Pass one list, one expected ID and one
original question or stable label per query. The adapter takes the first UUID from each list
and records an empty list as `None`. It accepts UUID objects and strings. To use a property
as the ID, pass its name as `id_key`, for example `id_key="source_id"`.

```python
import json
from pathlib import Path
from memora_checks.adapters.weaviate import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
results = [
    [{"uuid": "00000000-0000-0000-0000-000000000001", "properties": {"source_id": "returns"}}],
    [],
]  # Synthetic Weaviate hit lists, one per query
cases = to_cases(results, expected, questions=questions, id_key="source_id")
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

### Export first results from Pinecone

Pass one `index.query(...)` response as a plain dictionary with a `matches` list per query.
A bare list of matches is also accepted. Each match needs an `id`. The adapter uses the
first ID from each list and records an empty list as `None`.

```python
import json
from pathlib import Path
from memora_checks.adapters.pinecone import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
responses = [
    {"matches": [{"id": "returns", "score": 0.91}, {"id": "shipping", "score": 0.82}]},
    {"matches": []},
]  # Synthetic Pinecone query responses, one per query
cases = to_cases(responses, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

Repeat with the new results and save as `candidate.json`, then run
`memora-checks baseline.json candidate.json`. Keep the questions and expected IDs in the
same order. Each adapter requires `questions` as a keyword argument so a query
order mismatch can be detected rather than silently comparing the wrong rows.

### Export first results from Elasticsearch or OpenSearch

Pass one `client.search(...)` response per query, as the client returned it. The adapter
uses the first hit's `_id` and records an empty `hits` list as `None`. A search that timed
out or failed on some shards raises `ValueError`, because its hits may be incomplete. The
adapter does not import either client.

```python
import json
from pathlib import Path
from memora_checks.adapters.elasticsearch import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
responses = [
    {"hits": {"hits": [{"_id": "returns", "_score": 1.2}, {"_id": "shipping", "_score": 0.8}]}},
    {"hits": {"hits": []}},
]  # Synthetic search responses, one per query
cases = to_cases(responses, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

### Export first results from LlamaIndex

Pass one list of `NodeWithScore` objects returned by `retriever.retrieve(question)`
per query. The adapter reads only the first hit's `node.node_id` and records an
empty list as `None`. Use stable node IDs and the original questions or stable
labels for both runs. For document-level IDs, pass `source_key="file_name"` to
prefer the first node's metadata value, falling back to `node_id` if that key is
missing or null. The adapter is duck-typed and adds no dependency on LlamaIndex.

```python
import json
from pathlib import Path
from types import SimpleNamespace
from memora_checks.adapters.llamaindex import to_cases

questions = ["How do I return it?", "Is it free?"]
expected = ["returns", None]
# Synthetic NodeWithScore-like results; no model or service needed.
results = [[SimpleNamespace(node=SimpleNamespace(node_id="returns"), score=0.9)], []]
cases = to_cases(results, expected, questions=questions)
Path("baseline.json").write_text(json.dumps(cases), encoding="utf-8")
```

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

Checks 0.1.16 does not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.

Checks 0.1.16 no transmite datos de uso ni crea un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.
