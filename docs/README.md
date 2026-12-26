# Documentation

[Memora Checks](../README.md) compares two runs of a search system, question by question. These pages cover setup, one guide per kind of change, reference and research. [En español](README.es.md)

## Get started

**Using Claude or Dify?** [Download the one-question worksheet](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/docs/first-check.html) and open it in a browser. Assign anonymous IDs to the approved source and the top result before and after a change. Copy either the Claude request or the two Dify inputs. The worksheet works offline. Only send synthetic or authorized anonymous IDs to the service you choose.

With the defaults, expect HOLD in Claude or BLOCK in Dify. Select **Try a corrected result** and repeat for PASS. For a ranked Dify workflow, follow the [capture guide](../examples/dify-capture/README.md).


| Task | Page |
| --- | --- |
| Install, record two runs and compare them | [Usage](../README.md#usage) |
| Let `init` write the questions, the baseline and the workflow | [Python](../python/README.md#set-it-up-in-your-own-repository) · [Node.js](../javascript/README.md#set-it-up-in-your-own-project) |
| Compare files you already have | [Map your fields](../python/README.md#your-own-result-file) |
| Draft questions from a query log | [`memora-checks seed`](../python/README.md#questions-from-what-people-really-asked) |
| Decide how many questions to use | [Sample size study](../lab/02-smoke-tests/README.md) |
| Run it without installing a package | [One Python file](../examples/ranked/README.md) |

Before you run `init`: it reads your code, then calls the search function you choose, up to 70 times for the default 12 questions. If that function uses paid services, those calls may cost money. Use a test index and keep customer data out of files you commit. `seed` leaves out some personal data and keys but can miss names, so read the questions it picks.

You can also record questions without an expected source. The comparison then lists what changed and gives no verdict.

## Guides by change

- [Embedding model](guides/embedding-model-change.md)
- [Index or documents](guides/reindex.md)
- [Chunking](guides/chunking-change.md)
- [Reranker](guides/reranker-change.md)
- [Runtime, machine or quantization](guides/runtime-change.md)
- [LangChain retriever](guides/langchain-retriever.md)

## Continuous integration

- [GitHub Actions](../examples/github-actions/README.md): compare both versions of a pull request, with no saved baseline
- [README badge](../examples/github-actions/README.md#put-the-result-in-your-readme)
- [pytest fixtures](../python/README.md#inside-pytest)
- [pre-commit hook](guide.md#make-the-check-part-of-your-next-release)

## Reports

```sh
memora-checks before.jsonl after.jsonl --k 5 --format html --output report.html --report-only
```

The HTML report is a single file with question text and source IDs. Review it before you share it, and use synthetic cases or public datasets for public examples. [Sample report](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/ranked/report.html) · [Report formats](../python/README.md#a-report-you-can-open)

## Integrations

| Tool | Page |
| --- | --- |
| LangChain | [Compare two retrievers](guides/langchain-retriever.md) · [Record a chain](../python/README.md#langchain) · [`langchain-memora-checks`](../integrations/langchain/README.md) |
| LlamaIndex | [Check a reindex](../examples/stale-rag/README.md) |
| Ragas | [Compare two exports](../examples/ragas/README.md) |
| Promptfoo, DeepEval | [Reuse your evaluations](../examples/README.md#promptfoo-and-deepeval-reuse-your-existing-evaluations) |
| Qdrant, Chroma | [Adapters](../examples/adapters/README.md) |
| pgvector, Weaviate, Pinecone, Elasticsearch, OpenSearch | [Python adapters](../python/README.md#export-first-results-from-pgvector) |
| Haystack | [Pipeline example](../examples/haystack/README.md) |
| Dify | [Capture and compare](../examples/dify-capture/README.md) |
| Claude Code, Codex, Cursor | [Agent skills](../skills/README.md) |

## Reference

- [Python package and command line](../python/README.md)
- [Node.js package and command line](../javascript/README.md)
- [Extended guide](guide.md): first-result checks, reviewed baselines, notebooks and privacy

## Research

| Study | Finding |
| --- | --- |
| [Two-year upgrade of six RAG libraries](../reports/2026-12-two-year-upgrade/README.md) | Three libraries did not change a single question. In the other three, 68 questions gained their source and 31 lost it. |
| [LanceDB example](../examples/lancedb-upgrade/README.md) | Hits in the first five rose from 278 to 282 of 300. [Eight questions lost their source](../examples/lancedb-upgrade/eight-losses.md). |
| [Four retrieval changes on 3,672 queries](../research/rank-v4/README.md) | A cross-encoder kept Recall@10 identical and moved 214 queries out of the top three. |
| [Lab 01: retrieval depth](../lab/01-retrieval-depth/README.md) | Switching MiniLM-L6 to MPNet gained 367 top-three hits and lost 318. Searching six deep recovered 170 of the losses. |
| [Lab 02: sample size](../lab/02-smoke-tests/README.md) | A random sample of 20 of the 300 LanceDB questions misses every one of the eight losses 57% of the time. |
| [Lab 03: same source, wrong answer](../lab/03-same-source/README.md) | Five simulated flight changes earned full credit. Four replies misstated the same $414 refund. |
| [Lab 04: release decisions](../lab/04-would-you-ship/README.md) | Two airline agents score 50% and 59%. On one two-booking task the lower scorer went 4/4 and the higher scorer 0/4. |
| [Lab 05: memory regression](../lab/05-memory-regression/README.md) | 36 scenarios in English and Spanish. A license that ends at 11:00 or 11:01 changes the right answer. [Compare two agents](../lab/05-memory-regression/CHECK.md). |
| [Lab 06: agent handoff](../lab/06-agent-handoff/README.md) | Seven reasons to involve a human went in, seven came out and one rule changed. The test asks a second agent to decide from a 160-character note. |

**Correction, December 26, 2026:** in one of the five datasets, ArguAna, most queries retrieve their own text, which takes one of the three places. Without it, the reranker loses **182** of 1,500 hits and gains 386, and the embedding change loses **323** of 1,799 and gains 376. Thanks to John6666, who [found it](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Details](../research/rank-v4/README.md#correction-december-26-2026)

To run the LanceDB comparison in a notebook, [open it in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/compare.ipynb). It needs no key.

## Community

- [Tell us how a check went](https://github.com/danielfullsite/memora-checks/issues/new?template=tried-it.yml)
- [Get help with a first comparison](https://github.com/danielfullsite/memora-checks/issues/4)
- [Memora AI Knowledge Challenge](guide.md#memora-ai-knowledge-challenge)
- [Contribute](../CONTRIBUTING.md)

Share aggregate counts only. Keep private queries, documents and identifiers out of public threads.
