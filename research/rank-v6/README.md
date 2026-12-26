# Chunk size on 3,672 BEIR queries: same model, more of each document

[rank-v5](../rank-v5/README.md) swapped the embedding model and left everything else alone. This run does the opposite. The model stays (all-MiniLM-L6-v2 in fp32, the rank-v5 arm `l6_fp32`, which read the first 128 tokens of title + body) and the only change is how much of each document it reads. The median BEIR document here is about 260 tokens long, so the baseline never saw the second half of most documents. Four ways to read more, from the cheapest to the most common:

| Change | Recall@10 before → after | First result changed | First judged hit moved down | Left the top 3 |
|---|---|---|---|---|
| Read 256 tokens instead of 128, still one vector per document | 0.503 → 0.511 | 854 | 505 | 157 |
| 64-token windows, best window scores the document | 0.503 → 0.475 | **1,282** | 654 | 269 |
| 128-token windows, best window scores the document | 0.503 → 0.491 | 830 | 638 | 200 |
| 256-token windows, best window scores the document | 0.503 → 0.509 | 1,008 | 535 | 167 |

"First result changed" counts queries whose top document is a different one after the change, over all 3,672 queries. "Moved down" and "left the top 3" are counted, as in rank-v4 and rank-v5, only over the queries whose set of judged hits in the top 10 is identical before and after, so they are movement the recall metric cannot see. Per-corpus lines, mean top-10 overlap and MRR are in [results.txt](results.txt).

![Same 3,672 BEIR queries, same model, four ways to read each document](chart.svg)

## The line that matters

The third row reads the same 128-token window the baseline read. The only difference is that the rest of each document is indexed too and the best window wins. Recall@10 goes down, 0.503 → 0.491, and among the 2,041 queries whose judged hits at 10 did not change, 638 see their first hit move later against 249 that see it move earlier. Covering the whole document hurt more queries than it helped, with this model. Smaller windows made it worse: 64-token windows changed the first result for 1,282 queries, 35% of the set, and lost 2.7 points of recall.

The best average came from the cheapest change. Reading 256 tokens instead of 128, with no chunking at all, gained 0.8 points and still gave 854 queries, 23% of the set, a different first document.

Per corpus the direction is not even one way. SciFact gained with every chunking arm (0.774 → 0.800 to 0.815). ArguAna lost the most with 64-token windows (0.754 → 0.699; 402 first hits moved down against 219 up). NFCorpus lost recall or MRR with all three window sizes (MRR 0.513 → 0.472 to 0.498). FiQA lost with 64-token windows (0.427 → 0.386) and gained with 256 (0.448). A team that tunes chunk size on one corpus and ships it to another would be flying blind on exactly the questions that moved.

Chunking also costs index size. At 64 tokens FiQA's 57,638 documents became 185,801 vectors; across the five corpora the index grew from 100,785 vectors to 376,548, 3.7 times the baseline.

## Correction, December 26, 2026

ArguAna's queries are also documents in its collection, so most of them retrieve their own text. In the baseline, 1,249 of its 1,401 queries have it in first place. It is never judged relevant. [How it was found](../rank-v4/README.md#correction-december-26-2026)

These are the counts after dropping it from both lists. The saved lists hold 20 documents, so the next one fills the place. The other four corpora don't change.

| Change | Recall@10 before → after | First result changed | First judged hit moved down | Left the top 3 |
|---|---|---|---|---|
| Read 256 tokens instead of 128 | 0.509 → 0.518 | 1,381 | 517 | 159 |
| 64-token windows | 0.509 → 0.487 | **1,979** | 681 | 283 |
| 128-token windows | 0.509 → 0.500 | 1,307 | 659 | 192 |
| 256-token windows | 0.509 → 0.516 | 1,554 | 549 | 173 |

The changes moved 36% to 54% of first results, instead of 23% to 35%, while recall@10 moved between −2.2 and +0.9 points. With 128-token windows, 659 queries see their first hit move later and 254 see it move earlier, among the 2,073 whose judged hits at 10 did not change. ArguAna still loses the most with 64-token windows (0.771 → 0.728; 429 first hits moved down against 227 up).

The conclusions hold. Reading 256 tokens without windows still gives the best average, and 64-token windows still give the worst. The text, table and chart above keep the published counts. From the repository root, `python research/without_own_text.py` repeats this recount offline.

## Replay locally

From research/rank-v6. The first command reads only the frozen rankings and needs the standard library (Python 3.11+).

    python score.py                      # compare with results.txt
    python -m pip install -r requirements.txt
    python run.py <data_dir>             # downloads the model, writes <corpus>.json

`<data_dir>` holds the five BEIR zips from the public BEIR bucket; their SHA-256 are in [DATA-SHA256](DATA-SHA256), the model's in [MODELS-SHA256](MODELS-SHA256). Query ids and judged documents are read from `../rank-v4`, the baseline rankings from `../rank-v5`. The full run took about 4 hours 20 minutes on an Apple M2 with 8 GB ([run.log](run.log)); FiQA alone took 2 hours 30 minutes because 57,638 documents become up to 185,801 windows.

## Protocol

- Corpora and queries: exactly rank-v4's (SciFact 300, NFCorpus 323, ArguAna 1,401, SCIDOCS 1,000, FiQA 648).
- Baseline: rank-v5 `l6_fp32`, all-MiniLM-L6-v2 fp32 ONNX pinned by SHA-256, first 128 tokens of title + space + body, masked mean pooling, L2 normalization, float64 cosine.
- Arms, same model and pooling: `trunc256` reads the first 256 tokens, one vector per document. `chunk64`, `chunk128` and `chunk256` cut each document into windows of that many tokens on token boundaries with the model's own tokenizer, no overlap, re-encode each window with the usual special tokens, and score a document by its best window. Queries are encoded once at 128 tokens. Top 20 kept per query, ties broken by document id.
- Measure, per arm and corpus: recall@10 and MRR@10 for baseline and arm; among queries with an unchanged judged-hit set at 10, first judged hit later (down) or earlier (up) and crossings of position 3; over all queries, first returned document changed and mean top-10 overlap.

## What this does and does not show

- It shows that chunk size is a retrieval change like a model swap: it moved 23% to 35% of first results while recall@10 moved between −2.7 and +0.8 points.
- It does not say that chunking is wrong. One model, one pooling rule (best window), no overlap, no sentence-aware splitting. Other choices may well come out ahead on average; the per-query movement is the point, and it was large in every arm.
- fp32 on one machine (arm64). Without quantized kernels the rankings should replay closely elsewhere; the frozen `<corpus>.json` files replay exactly with `score.py`.
- BEIR judgments are incomplete; a "lost" judged hit may be replaced by an unjudged relevant document. That cuts both ways and does not change the counts of movement.
