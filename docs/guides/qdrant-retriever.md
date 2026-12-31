# Test a Qdrant retriever after changing anything behind a collection

You changed the embedding model, the chunking, the payload or a document behind a Qdrant collection. This tells you which questions stopped finding their source. Both versions run over the same frozen questions and you compare what each one returned, question by question. No server, no model, no API key and no account are needed for the example below.

```sh
pip install memora-checks qdrant-client
```

## Five steps

1. **Freeze the questions** with the `payload["source"]` of the document that answers each one. Use the payload field, not the Qdrant point id: `upsert` overwrites points by id, so re-uploading a document can give the same text a new id. A payload `source` you set yourself stays the same across reindexes.
2. **Record the ranked IDs before the change** with `memora_checks.ranked.record()`.
3. **Record the ranked IDs after the change** with the same questions and `k`.
4. **Compare** the two files question by question: `memora-checks before.jsonl after.jsonl --k 3`.
5. **Read the per-question lines**, not the average. A recall that looks unchanged can hide one question losing its source while another gains one.

## A complete example you can run now

The toy `embed()` below uses a small vocabulary; for your own collection, pass the function that produced its vectors. See [`examples/adapters/qdrant_adapter.py`](../../examples/adapters/qdrant_adapter.py) for the adapter pattern.

```python
from memora_checks import ranked
from qdrant_client import QdrantClient, models

vocab = ["return", "days", "invoice", "billing", "ship", "canada"]


def embed(text):
    words = text.lower()
    v = [float(w in words) for w in vocab]
    return v if any(v) else [1e-6] * len(vocab)


def build(client, name, texts):
    client.create_collection(name, vectors_config=models.VectorParams(size=len(vocab), distance=models.Distance.COSINE))
    client.upsert(name, points=[
        models.PointStruct(id=i, vector=embed(text), payload={"source": source})
        for i, (source, text) in enumerate(texts.items(), 1)
    ])


def retrieve(client, collection, k=3):
    def ranked_sources(question):
        points = client.query_points(collection, query=embed(question), limit=k).points
        return [point.payload["source"] for point in points]
    return ranked_sources


questions = {
    "How many days do I have to return an order?": ["returns-v2"],
    "Where can I download an invoice?": ["billing-v1"],
    "Do you ship to Canada?": ["shipping-v1"],
}

client = QdrantClient(":memory:")
build(client, "before", {
    "returns-v2": "Returns: you have 30 days after delivery to return an order.",
    "billing-v1": "Invoices: download an invoice from the billing page.",
    "shipping-v1": "Shipping: we ship to Canada and the United States.",
    "faq-v1": "FAQ: return within 30 days.",
    "terms-v1": "Terms: how to return an order.",
})
build(client, "after", {
    "returns-v2": "Our policy allows sending back purchases within a month of receipt.",
    "billing-v1": "Invoices: download an invoice from the billing page.",
    "shipping-v1": "Shipping: we ship to Canada in 3 days; return shipping is free.",
    "faq-v1": "FAQ: return within 30 days.",
    "terms-v1": "Terms: how to return an order.",
})

ranked.record("before.jsonl", questions, retrieve(client, "before"))
ranked.record("after.jsonl", questions, retrieve(client, "after"))
```

```sh
memora-checks before.jsonl after.jsonl --k 3
```

With the `after` text above, the comparison reports a `WORSE` line (real output from a fresh virtualenv, see the PR):

```text
recall@3: 1.0 before, 0.6667 after (3 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE How many days do I have to return an order?: lost returns-v2 (rank 2 -> not returned)
```

The rewritten returns text dropped the words `return` and `days` that the toy embedder looks for, so its vector no longer matches the question. The one-line fix is to keep those words in the edited document:

```python
    "returns-v2": "Returns: you have 30 days to return an order.",
```

Re-run the example and `memora-checks before.jsonl after.jsonl --k 3` now reports:

```text
recall@3: 1.0 before, 1.0 after (3 questions)
0 worse, 0 better, 0 mixed, 0 lower
```

## With your own collection

- Replace `embed()` with the embedding function that produced the vectors in your collection (see [`examples/adapters/qdrant_adapter.py`](../../examples/adapters/qdrant_adapter.py)).
- Replace `client.query_points(...).points` with the call your retriever uses; take the ordered source IDs from the payload field you froze in step 1, not from `point.id`.
- Keep a stable `source` in every point's payload. A point id is not stable after a re-upload: deleting and re-inserting the same document can assign a different id, which would look like a lost document even when nothing changed.
- If your collection uses a named vector, pass `using="..."` to `query_points` and keep the same name for both runs.

## Before you trust the result

- Pick questions with a single clear answer and freeze them before you edit anything.
- Compare the same `k` that reaches your model.
- With an approximate index, two builds of the same version can differ. Record several runs in two folders and compare the folders.
- It checks which documents came back, not the answer your model writes.

[The package](../../python/README.md) · [The LangChain twin](langchain-retriever.md) · [The same check without LangChain](embedding-model-change.md)
