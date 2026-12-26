# Catch retrieval regressions that averages hide

[Does evidence arrive too late? Three offline checks for chunk budgets, citations and video segments](rank-budget/)

[Why is my RAG getting worse even though recall has not changed?](scifact/) · Reproduce the 300-query SciFact benchmark with LangChain and LlamaIndex replay.
**Memora — AI knowledge regression testing.** A runnable offline example for LangChain and LlamaIndex. No Memora account, LLM API key or hosted backend is needed for this synthetic demonstration.

## Test stale retrieval after reindexing in LangChain or LlamaIndex

Run one synthetic failure and its fix with no model key. Then use your own retriever locally and repeat after a rebuild. Keep private data out of hosted notebooks.

- [LangChain notebook](https://github.com/danielfullsite/memora-checks/blob/main/examples/stale-rag/langchain-reindex.ipynb) · [Open in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/stale-rag/langchain-reindex.ipynb)
- [LlamaIndex notebook](https://github.com/danielfullsite/memora-checks/blob/main/examples/stale-rag/llamaindex-reindex.ipynb) · [Open in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/stale-rag/llamaindex-reindex.ipynb)

## Why does RAG still retrieve outdated documents?

The current policy ranks first, but an obsolete revision reaches the model at rank two. Recall@2 is still 100%. [Compare your own ranked IDs locally](https://memora.services/rag-stale-documents?utm_source=github&utm_medium=referral&utm_campaign=stale_rag) · [Detector en español](https://memora.services/es/fuentes-obsoletas-rag?utm_source=github&utm_medium=referral&utm_campaign=stale_rag).

[Run the Python or Node.js example](stale-rag/) with a failing and a corrected fixture. Repeat after each reindex with LangChain or LlamaIndex. The example checks the top k results separately from the SDK’s first-result comparison.

## Compare two Ragas exports

[Run the Ragas example](ragas/) to find the questions that lost a reference source even when their ID recall stayed flat. Compare two local JSONL files with the standard library. The output uses aggregate counts by default.

## Vector store adapters

[Qdrant and Chroma adapters](adapters/): one function each, offline demos that name the question that broke.

## Haystack 2

[Offline Haystack pipeline example](haystack/): BM25 over an in-memory store, three reviewed questions, one rewritten article, and the question that lost its source named in the output.

## Install and reproduce

Clone this public SDK repository over HTTPS and run from its root. For a fresh Python 3.11 environment, choose **only** the framework you use.

**LangChain**
```bash
python3.11 -m venv .venv-langchain
source .venv-langchain/bin/activate
python -m pip install --only-binary=:all: memora-checks==0.1.3 langchain-core==1.9.5
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false python examples/framework_retrieval.py --framework langchain
```

**LlamaIndex**
```bash
python3.11 -m venv .venv-llamaindex
source .venv-llamaindex/bin/activate
python -m pip install --only-binary=:all: memora-checks==0.1.3 llama-index-core==0.14.26
python examples/framework_retrieval.py --framework llamaindex
```

Already using either framework? In your application's existing environment, install only `memora-checks==0.1.3` and reuse your existing retriever. Keep your framework version unchanged and validate compatibility with your environment. You do not need to clone this repository if you write your own callback using `memora_checks.collect` and `memora_checks.check`.

If both compatible frameworks are installed, use `--framework both` (or omit the option). The single-framework runs explicitly verified that the other framework was absent. All three isolated jobs and the original default invocation passed: [public CI evidence, Dec 16, 2026](https://github.com/danielfullsite/memora-checks/actions/runs/49927743044). This verifies pinned native APIs and synthetic cases, not an external production deployment.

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

## Promptfoo and DeepEval: reuse your existing evaluations

[Local interoperability example](paired_framework_exports.py). These two bridges validate the documented export/observation contracts against synthetic fixtures using Memora Checks 0.1.3. **Native synthetic interoperability verified 2026-12-16** with Promptfoo 0.128.0 and DeepEval 4.3.7, using the published Memora Checks 0.1.3 SDK. Both jobs completed successfully: [public run and logs](https://github.com/danielfullsite/memora-checks/actions/runs/49924934727). Promptfoo executed a deterministic local script provider and emitted real JSONL files; DeepEval instantiated native LLMTestCase objects with structured source IDs. Both detected one new regression despite equal 2/3 accuracy and accepted the repaired 3/3 version. See [native smoke source](native_framework_smoke.py). No grading model, API key, hosted evaluation service, or customer data used. This is version-scoped synthetic compatibility, not partner certification, production correctness or proof of adoption.

These are examples, not official integrations or plugins.

Run the zero-model, zero-network contract demonstration with the installed Memora Checks SDK alone:

```sh
python examples/paired_framework_exports.py
```

Expected: both bridges detect the equal-accuracy regression, accept the repaired version and reject incomplete or duplicated observations. The example has eleven assertions; exit 0 means the demonstration succeeded, not that your application passed.

### Promptfoo: check a local JSONL export

Use the [documented JSONL output](https://www.promptfoo.dev/docs/configuration/outputs/) with exactly one prompt/provider result per test case and the same ordered, reviewed labels across versions. Set up your own local provider to emit this explicit JSON object as its output (it may be JSON text):

```json
{"question":"returns","knowledge_id":"returns:v2"}
```

Use `null` for a recorded abstention, not a failed provider call. Do not treat an answer, a grade or an arbitrary chunk of text as a stable knowledge ID. Export the actual retrieved first source ID from your development pipeline. Keep the reviewed expected source IDs independent of the provider. Use previously captured exports if available; no Promptfoo run is needed to compare files. If you generate a new export, use a local provider and avoid paid assertions, disable telemetry/sharing, and keep data local.

From the repository root with the SDK installed:

```python
from examples.paired_framework_exports import read_promptfoo_jsonl, from_promptfoo_jsonl, compare

labels = [{"question": "returns", "expected": "returns:v2"}]  # replace with reviewed cases
baseline = from_promptfoo_jsonl(labels, read_promptfoo_jsonl("baseline.jsonl"))
candidate = from_promptfoo_jsonl(labels, read_promptfoo_jsonl("candidate.jsonl"))
report = compare(baseline, candidate, min_accuracy=100)  # choose a reviewed threshold
print(report.to_dict())
raise SystemExit(0 if report.passed else 1)
```

Pin and validate your actual Promptfoo version before using this bridge. Its export must include `testIdx` and `response.output`. Missing, duplicate, mismatched or error observations fail explicitly; use one evaluation per version, not a mix of providers. The local bridge does not prove the provenance or freshness of the input file.

### DeepEval: compare actual retrieved source IDs

The [DeepEval test case contract](https://deepeval.com/docs/evaluation-test-cases) describes structured retrieval context with a `source` field. Populate that field with your own reviewed stable source/version ID when creating test cases from your retrieval pipeline. Plain context strings alone are insufficient for identity comparisons.

```python
from examples.paired_framework_exports import from_deepeval_cases, compare

# labels: reviewed list of question/expected source-ID rows
# baseline_cases and candidate_cases: your existing populated LLMTestCase lists
baseline = from_deepeval_cases(labels, baseline_cases)
candidate = from_deepeval_cases(labels, candidate_cases)
report = compare(baseline, candidate, min_accuracy=YOUR_REVIEWED_THRESHOLD)
print(report.to_dict())
raise SystemExit(0 if report.passed else 1)
```

An observed empty list counts as abstention; missing context or an unlabeled first source is invalid. Do not instantiate a paid model or run DeepEval grading solely for this check. The bridge compares top-1 identity, not the correctness of generated answers, and complements rather than replaces your existing metrics. Pin and test your actual DeepEval version before relying on the bridge.

On the next distinct knowledge update, repeat the same paired check and preserve the reviewed baseline until your release decision. [Share optional sanitized milestone feedback](https://github.com/danielfullsite/memora-checks/issues/4), never prompts, documents, IDs, credentials or raw results.

## Can RAG lose evidence if Recall@2 and MRR stay flat?

Memora hidden evidence v1 enumerates 36 retrieval runs and all 1,260 ordered pairs of different runs. Run [the Python script](hidden_losses.py) with `python examples/hidden_losses.py` from the repository root. Only the standard library is required.

Each of two queries requires both of its own sources (AB or CD). Rank two distinct IDs from those two and one irrelevant X. For each query compare the old required IDs found with the new ones. Flag a loss if any previously retrieved required ID disappears, even if another required ID replaces it.

Of 896 pairs with a loss, 168 preserve all four averages at k=2 (recall, hit rate, fraction with both sources and mean reciprocal rank). In 64 of those 168 a query's recall drops. In the other 104 the identity of evidence changes without a per-query recall drop. Hit rate is always 1 by construction. These counts describe an exhaustive synthetic fixture, with no estimate of production prevalence or answer quality.

[Inspect the four example rows](https://memora.services/rag-retrieval-metrics?case=support#hidden-evidence). For real exports, keep query IDs and labels fixed across builds and compare parent source IDs before generation. Use the framework notebooks above to obtain ranked results.
