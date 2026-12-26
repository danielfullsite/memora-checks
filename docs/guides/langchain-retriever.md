# Test a LangChain retriever after changing the embedding model

You changed the embedding model, the chunk size, the vector store or a reranker behind a LangChain retriever. This tells you which questions stopped finding their source. It runs both versions over the same questions and compares what each one returned. It runs on your machine and needs no account.

```sh
pip install langchain-memora-checks
```

## With your own retrievers

Write down the questions you can't afford to break, each with the `metadata["source"]` of the document that answers it:

```python
from langchain_memora_checks import compare_retrievers, report

questions = {
    "What is the refund window?": ["policies/returns.md"],
    "How do I get an invoice?": ["billing/invoices.md"],
}

result = compare_retrievers(old_store.as_retriever(), new_store.as_retriever(), questions, k=4)
print(report(result))
```

Set `k` to the number of documents that reach your prompt. Many LangChain vector store retrievers return four unless you change `search_kwargs`. Build the new index next to the old one, so both can answer.

## A complete example you can run now

No model and no key. Two toy embeddings stand in for the old and the new model: one compares whole words, the other groups of three letters. LangChain's in-memory store needs NumPy: `pip install numpy`.

```python
import re
from collections import Counter

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_memora_checks import compare_retrievers, report

documents = {
    "cancel.md": "To cancel, open the order and press Cancel before it ships.",
    "ordering.md": "How do I place my order? Add items to the cart and pay.",
    "refunds.md": "Refunds reach your card in five days.",
    "stores.md": "Our stores open from nine to six.",
}
questions = {
    "How do I cancel my order?": ["cancel.md"],
    "Has the refund arrived?": ["refunds.md"],
    "When do stores open?": ["stores.md"],
}


class ToyEmbeddings(Embeddings):
    """Stands in for a real model. Put yours here."""

    def __init__(self, pieces):
        self.pieces = pieces

    def embed_query(self, text):
        vector = [0.0] * 4096
        for piece, count in Counter(self.pieces(text.lower())).items():
            vector[sum(ord(c) * 31**i for i, c in enumerate(piece)) % 4096] += count
        return vector

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


def build(embeddings):
    store = InMemoryVectorStore(embeddings)
    store.add_documents([Document(text, metadata={"source": name}) for name, text in documents.items()])
    return store.as_retriever(search_kwargs={"k": 4})


SMALL_WORDS = {"has", "how", "do", "i", "my", "to", "the", "and", "in", "it", "when", "your", "our", "from", "get"}
old_model = ToyEmbeddings(lambda text: [w for w in re.findall(r"\w+", text) if w not in SMALL_WORDS])
new_model = ToyEmbeddings(lambda text: [text[i : i + 3] for i in range(len(text) - 2)])

result = compare_retrievers(build(old_model), build(new_model), questions, k=1)
print(report(result))
```

```text
recall@1: 0.6667 before, 0.6667 after (3 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE How do I cancel my order?: lost cancel.md (rank 1 -> rank 2)
```

The average is the same in both versions. One question gained its document and another lost it: "How do I cancel my order?" now returns the page about placing an order. Change `k=1` to `k=2` and the loss disappears, because the right page is still second.

## Make it fail your tests

Put the comparison in a test, so a change that breaks a question can't be merged unnoticed:

```python
def test_no_question_loses_its_source():
    result = compare_retrievers(build(old_model), build(new_model), questions, k=4)
    assert not result["worse"] and not result["mixed"], report(result)
```

`mixed` holds the questions that lost one expected source and gained another.

## When the old index is already gone

Save a run before the change and compare the files afterwards:

```python
from langchain_memora_checks import record

record(retriever, questions, "before.jsonl")  # then change the model and rebuild the index
record(retriever, questions, "after.jsonl")
```

```sh
memora-checks before.jsonl after.jsonl --k 4
```

## Before you trust the result

- Pick a `source` that stays the same when you rebuild the index. If your documents have none, pass `source_id=lambda doc: doc.metadata["path"]`.
- With an approximate index, two builds of the same version can differ. Record several runs of each version in two folders and compare the folders.
- It checks which documents came back, not the answer your model writes.

[The package](../../integrations/langchain/) · [The same check without LangChain](embedding-model-change.md) · [Recorder for chains and agents](../../python/README.md#langchain)
