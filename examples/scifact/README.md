# Why is my RAG getting worse even though recall hasn't changed?

Averages can hide which questions lost evidence. Compare the relevant source IDs in each query’s top k before and after rebuilding. Inspect losses separately from gains before changing the prompt. If the same sources remain, check rank, chunk content, freshness, context truncation and generation separately.

## Memora SciFact retrieval audit v1

On all 300 test queries in [BEIR SciFact](https://github.com/beir-cellar/beir), indexing a title twice instead of once left macro Recall@5 exactly **13067/18000 (72.5944%)** in both runs. Two queries lost a judged source and two gained one.

| Query | Lost ID | Gained ID |
|---|---|---|
| 768 | 6421792 | — |
| 830 | 1897324 | — |
| 598 | — | 25742130 |
| 1395 | — | 17717391 |

[Inspect the rankings](ranks.json) · [All 30 comparisons](results.json) · [Test your ranked IDs locally in the browser](https://memora.services/rag-retrieval-metrics#scifact)

This is an exploratory counterexample selected after comparing 0, 2 and 3 copies of the title against 1 at k=1 through 10. At k=10 with two copies recall actually fell from 79.0944% to 79.0778%. The experiment measures retrieval against positive judgments only. It does not measure generated answers, establish that every labeled document is necessary or estimate production failure rates.

## Recompute from public data

From this directory on Linux with Python 3.11+ and curl, run:

```sh
curl -fL https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip -o /tmp/scifact.zip
python benchmark.py /tmp/scifact.zip /tmp/ranks.json >/tmp/results.json
diff -u results.json /tmp/results.json
diff -u ranks.json /tmp/ranks.json
```

The script verifies the archive SHA-256 before reading 5,183 records. It uses lowercase Unicode word tokens, distinct query terms and BM25 with k1=1.2, b=0.75, positive log IDF and lexical document ID tie breaks. Each title repetition changes term counts and document length. Compute exact recall per query using distinct positive IDs, then take the unweighted mean. Only IDs and scores are included here. Credit [Wadden et al., SciFact](https://aclanthology.org/2020.emnlp-main.609/) and [Thakur et al., BEIR](https://arxiv.org/abs/2104.08663).

## Replay with LangChain and LlamaIndex

```sh
python -m venv .venv
.venv/bin/python -m pip install langchain-core==1.9.5 llama-index-core==0.14.26
.venv/bin/python replay.py
```

[Replay](replay.py) feeds saved IDs through native retrievers and checks every rank against the fixture. Both frameworks replay the same rankings. Neither produced the original BM25 scores. These are Memora examples maintained independently of the framework teams.

For a live index use [the framework notebooks](../README.md). Hold query IDs, relevance judgments and k fixed. Save the results before reindexing, rerun after changing the index and inspect each newly missing source. Keep private queries local.

## Independent replication

For a quick check of the saved rankings, run `python verify_ranks.py`. It independently recomputes the two means and the lost/gained IDs from `ranks.json`, without the corpus or a framework. It uses the same saved judgments and rankings, so it does not independently validate their generation or the selection of the counterexample.

To challenge the result, recompute the rankings and means from the public data, or change the tokenizer or corpus and report the full grid, the dataset version, missing IDs and differences, including failures to reproduce. [Open a replication report](https://github.com/danielfullsite/memora-checks/issues/new?title=SciFact%20replication). Do not include private data.
