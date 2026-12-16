# Catch retrieval regressions that averages hide

**Memora — AI knowledge regression testing.** A runnable offline example for LangChain and LlamaIndex. No Memora account, LLM API key or hosted backend is needed for this synthetic demonstration.

## Install and reproduce

Clone this public SDK repository over HTTPS and run from its root:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install memora-checks==0.1.3 langchain-core==1.9.5 llama-index-core==0.14.26
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false python examples/framework_retrieval.py
```

[PyPI](https://pypi.org/project/memora-checks/0.1.3/) · [npm](https://www.npmjs.com/package/memora-checks) · [GitHub Marketplace action](https://github.com/marketplace/actions/memora-release-gate)

The example calls the actual LangChain and LlamaIndex retriever APIs with deterministic synthetic documents. Both returned these paired counts when executed on 2026-12-16:

| Run | Accuracy | Regressions | Fixes | Decision |
| --- | --- | --- | --- | --- |
| Baseline | 2/3 | — | — | reference |
| Candidate | 2/3 | 1 | 1 | FAIL |
| Corrected | 3/3 | 0 | 1 | PASS |

## LangChain: test retrieval before changing an index

Use the `langchain_callback` adapter in the example with your own retriever implementing `invoke(question)`. Store a reviewed stable knowledge ID in document metadata. A retrieval result with no ID fails explicitly instead of masquerading as abstention.

## LlamaIndex: keep knowledge identity stable through reindexing

Use the `llamaindex_callback` adapter with your own retriever implementing `retrieve(question)`. Read the reviewed knowledge ID from the first node's metadata. Avoid generated node IDs that change during reindexing.

## Turn the first evaluation into a recurring check

1. Prepare labeled, representative questions with expected document/version IDs or null for a true abstention. Keep the reviewed labels stable across both runs.
2. Collect baseline observations against your accepted retriever, then generate fresh candidate observations using your proposed index or retriever.
3. Run `memora_checks.check(baseline, candidate, max_regressions=0, min_accuracy=YOUR_REVIEWED_THRESHOLD)`. Return a nonzero exit code if `report.passed` is false. Store only appropriately sanitized evaluation data and review changes to labels independently.
4. Repeat for changes to chunking, embeddings, indexing or knowledge versions. Use a required CI check only after validating your workflow.

The script asserts both expected decisions; its exit 0 means the demonstration succeeded, not that every candidate passed. This checks top-1 identity and abstention, not answer correctness, ranking beyond top-1, or general safety. Three synthetic questions are not enough to certify a real application. No official LangChain/LlamaIndex partnership is implied.

Official framework APIs: [LangChain BaseRetriever](https://reference.langchain.com/python/langchain-core/retrievers/BaseRetriever) and [LlamaIndex custom retrievers](https://docs.llamaindex.ai/en/stable/examples/query_engine/CustomRetrievers/).
