# Test a Haystack retriever after a change

A ferry timetable still says when the last boat leaves. After a rewrite,
can a passenger asking about the ferry still find it in the first three results?

This example runs locally with synthetic documents, no model and no API key.
For the paired check, see the [existing Haystack example](../../examples/haystack/retrieval_regression.py).
Here we record the order of the sources so we can check the first three.

```sh
python -m pip install haystack-ai==3.6.0 memora-checks==0.1.26
```

## 1. Freeze the questions and their sources

Read each document and choose the source that answers the question.
Keep these labels fixed across both runs, even if the wording changes.
Save this block as `ferry.py`.

```python
import os

os.environ["HAYSTACK_TELEMETRY_ENABLED"] = "False"

from haystack import Document
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever
from haystack.document_stores.in_memory import InMemoryDocumentStore
from memora_checks.ranked import record

questions = {
    "When does the last ferry depart?": ["timetable"],
    "Where can I rent bicycles?": ["rentals"],
}

before = {
    "timetable": "The last ferry will depart at midnight.",
    "tickets": "Buy ferry tickets online.",
    "parking": "Ferry parking costs five coins.",
    "pets": "Ferry passengers may bring pets.",
    "rentals": "Rent bicycles beside pier two.",
}
after = before.copy()
after["timetable"] = "Final sailing at midnight."


def capture(path, texts):
    store = InMemoryDocumentStore()
    store.write_documents([
        Document(content=text, meta={"source": source})
        for source, text in texts.items()
    ])
    retriever = InMemoryBM25Retriever(document_store=store, top_k=5)

    def retrieve(question):
        docs = retriever.run(query=question)["documents"]
        return [doc.meta["source"] for doc in docs]

    record(path, questions, retrieve)


capture("before.jsonl", before)
capture("after.jsonl", after)
```

In Haystack 3.x, use `Document(content=text)` rather than `Document(text)`:
the first positional argument corresponds to the document ID, not its content.

## 2. Record the baseline

The first call to `capture` builds the original index and records up to five source
IDs per question in retrieval order. The expected IDs come from `questions`.

## 3. Record the change

The second call builds a separate index with just the timetable rewritten.
Run the script once to produce both files.

```sh
python ferry.py
```

## 4. Compare the first three results

Suppose only three documents reach the reader. Record up to five to distinguish
a lower rank from a missing result, then check the three that matter.

```sh
memora-checks before.jsonl after.jsonl --k 3
```

## 5. Read the line for each question

On Python 3.12.10 with haystack-ai 3.6.0 and memora-checks 0.1.26,
the comparison exits with code 1 and prints:

```text
recall@3: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE When does the last ferry depart?: lost timetable (rank 1 -> not returned)
```

The bicycle question still finds `rentals`. For the ferry question,
`after.jsonl` lists only `tickets`, `parking` and `pets`. Increasing the
cutoff would not help. BM25 lost the words that linked the timetable
to the question, even though the departure time stayed the same.

Replace the line that rewrites the timetable with this one:

```python
after["timetable"] = "Last ferry services depart at midnight."
```

Run the script and comparison again with the same questions and cutoff.
The timetable returns to first place. The comparison exits with code 0:

```text
recall@3: 1.0 before, 1.0 after (2 questions)
0 worse, 0 better, 0 mixed, 0 lower
```

## With your own pipeline

In a pipeline with a component named `retriever`, replace the call to
`retriever.run` inside `retrieve` with these lines, using your pipeline's
inputs and component name. Request the intermediate output explicitly
if another component consumes it.

```python
result = pipeline.run(
    {"retriever": {"query": question}},
    include_outputs_from={"retriever"},
)
docs = result["retriever"]["documents"]
```

Keep the returned order. If a reranker decides which documents reach the
prompt, capture its output instead. Use the same stage in both runs.

Set `doc.meta["source"]` at ingestion to a stable path or article ID.
Use `doc.id` if you assign it yourself and preserve it across rebuilds.
Haystack's generated ID depends on the content, so a rewrite can change
the ID even when the document still answers the question.
