# langchain-memora-checks

Retrieval regression testing for LangChain. Record the sources a retriever or chain returns for your questions, change something (the embedding model, the chunking, a reranker, a reindex), and see which questions lost their source. Recall can stay flat while that happens; this names the question. [See a complete example](https://github.com/danielfullsite/memora-checks/blob/main/docs/guides/langchain-retriever.md) that runs with no model and no key.

Part of [Memora Checks](https://github.com/danielfullsite/memora-checks). Standard library plus `langchain-core`; nothing leaves your machine.

```sh
pip install langchain-memora-checks
```

For code that is not released yet, install it from the repository (needs Git):

```sh
pip install "git+https://github.com/danielfullsite/memora-checks#subdirectory=integrations/langchain"
```

## Compare two versions in one call

```python
from langchain_memora_checks import compare_retrievers, report

questions = {
    "What is the refund window?": ["policies/returns.md"],
    "How do I get an invoice?": ["billing/invoices.md"],
}

result = compare_retrievers(old_store.as_retriever(), new_store.as_retriever(), questions, k=5)
print(report(result))
assert not result["worse"], "a question lost its source"
```

```text
recall@5: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE What is the refund window?: lost policies/returns.md (rank 1 -> not returned)
```

`before` and `after` can be retrievers, vector stores' `.as_retriever()`, or whole chains that call a retriever: the recorder sits in LangChain's callbacks, so your code does not change. Pass only a list of questions if you have no expected sources yet; then `result["changed"]` lists the questions whose first `k` results gained or lost a source.

## Record now, compare later

When the two versions do not run in the same process (a reindex in CI, a model swap next week), save each run and compare the files with the `memora-checks` command:

```python
from langchain_memora_checks import record

record(chain, questions, "before.jsonl")
# ... change the index, the model or the chunking ...
record(chain, questions, "after.jsonl")
```

```sh
memora-checks before.jsonl after.jsonl --k 5    # exit 1 when a question lost its source
```

Or hand the recorder to your own loop, exactly as in `memora_checks.langchain`:

```python
from langchain_memora_checks import RetrievalRecorder

recorder = RetrievalRecorder("before.jsonl", relevant=questions)
for question in questions:
    chain.invoke(question, config={"callbacks": [recorder]})
```

## How a document is named

By `metadata["source"]`, then by its `id`. Pick one that survives a rebuild of the index; many vector stores give each chunk a new random id. Pass `source_id=lambda doc: doc.metadata["path"]` to use another field.

## Before you rely on it

- One retrieval per question. An agent that searches several times for one question needs the recorder and your own list of IDs.
- When one retriever calls others, only the final list is saved. Calls that skip the retriever, such as `similarity_search`, are not seen by LangChain callbacks.
- Does your app rewrite the question first? Add `"metadata": {"question_id": "refund"}` to `config` and use that name in `questions`.
- It checks which sources were retrieved, not the wording of the answer.

## Run the tests

```sh
pip install ./python ./integrations/langchain numpy   # numpy only for the in-memory vector store in the tests
python -m unittest discover -s integrations/langchain/tests -v
```
