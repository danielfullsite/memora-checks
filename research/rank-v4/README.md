# Rank regressions across four retrieval changes on 3,672 BEIR queries

Extends [rank-v3](../rank-v3/README.md) (623 queries, two corpora, three arms) to five corpora and adds a real cross-encoder arm. Same question: when a retrieval change leaves the headline metric alone, how many individual questions still get worse?

## Result

| Arm | Recall@10 | First judged hit moved down | up | Left the top 3 | Entered the top 3 |
|---|---|---|---|---|---|
| Cross-encoder rerank | identical by construction | **495** | 818 | **214** | 405 |
| Bi-encoder rerank | identical by construction | 485 | 885 | 220 | 460 |
| Hybrid (RRF) | changes | 310 | 682 | 143 | 319 |
| Dense | changes | 385 | 484 | 192 | 253 |

Counts are over the queries whose judged hit set in the top 10 is identical before and after (2,183 of 3,672 for the two rerank arms). The two rerank arms reorder the same BM25 top ten, so Recall@10 says nothing changed and MRR@10 goes up, while 214 queries no longer have any judged hit in the first three documents. Per-corpus lines are in [results.txt](results.txt).

![Same 3,672 BEIR queries, four retrieval changes](chart.svg)

## Correction, December 26, 2026

ArguAna's queries are also documents in its collection. In the saved BM25 lists, 1,291 of its 1,401 queries retrieve their own text first. It is never judged relevant, so it takes one of the three places. [John6666 found this](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4) while repeating the study.

These are the counts after dropping that document from both lists, without retrieving another one to replace it. The other four corpora don't change.

| Arm | Left the top 3, as published | Without the query's own text | Entered the top 3, as published | Without the query's own text |
|---|---|---|---|---|
| Cross-encoder rerank | 214 | **182** | 405 | 386 |
| Bi-encoder rerank | 220 | **184** | 460 | 432 |
| Hybrid (RRF) | 143 | **127** | 319 | 294 |
| Dense | 192 | **185** | 253 | 227 |

For the cross-encoder, the share of queries that lose their evidence goes from 214 of 1,388 (15%) to 182 of 1,500 (12%). The table and chart above keep the published counts. `python without_own_text.py` repeats this recount offline.

## Replay locally

From research/rank-v4. The first command reads only the frozen rankings and needs the standard library (Python 3.11+).

    python score.py                      # compare with results.txt
    python -m pip install -r requirements.txt
    python bm25.py <data_dir> arguana scidocs fiqa   # BM25 baselines; scifact/nfcorpus come from ../rank-v2
    python run.py <data_dir>             # downloads models, writes <corpus>.json
    python score.py

`<data_dir>` holds the five BEIR zips from the public BEIR bucket; their SHA-256 are in [DATA-SHA256](DATA-SHA256), the models' in [MODELS-SHA256](MODELS-SHA256). The full run took about 30 minutes on an Apple M2 with 8 GB; FiQA (57,638 documents) is the long part.

## Protocol

- Corpora: SciFact (300 queries), NFCorpus (323), ArguAna (1,401), SCIDOCS (1,000), FiQA (648). Only queries with at least one judged relevant document.
- BM25: inverted index, k1 = 1.2, b = 0.75, IDF ln((N + 1) / (df + 0.5)), tokens `[a-z0-9]+`, title and text. Reproduces the rank-v2 top 20 exactly on SciFact and NFCorpus (300/300 and 323/323 identical lists).
- Dense: all-MiniLM-L6-v2, ONNX quint8, masked mean pooling, L2 normalization, exact cosine scan in float64. Title, space, body; 128 tokens max.
- Hybrid: reciprocal rank fusion (k = 60) of BM25 top 20 and dense top 20.
- Bi-encoder rerank: BM25 top 10 reordered by the dense cosine.
- Cross-encoder rerank: BM25 top 10 reordered by [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2), ONNX quint8, query and document truncated together to 256 tokens.
- Measure, per arm and corpus: among queries whose set of judged hits in the top 10 is unchanged, count first judged hit later (down) or earlier (up), and crossings of position 3 in each direction.

## What this does and does not show

Rank-v3 was run on x86 and its frozen rankings were kept as published. This run is from one arm64 machine (Apple M2, onnxruntime 1.32.0, quint8 kernels tuned for AVX2). On SciFact and NFCorpus the dense top-1 agrees with rank-v3 on 93% of queries and the mean displacement inside a reranked list is 0.19 positions, so the bi-encoder counts differ by a few queries (SciFact rerank: 51 down here, 52 in v3). Near ties move with the hardware; the direction and size of the effect do not. Replay from the frozen JSON is exact on any machine.

BEIR labels are incomplete, the cutoff at three is a stand-in for a context window, and nothing here measures generated answers. The claim is the narrow one from v3, now on six times as many queries and with the reranker people actually deploy: an average cannot tell you which questions broke, and a paired comparison can.
