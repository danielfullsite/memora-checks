# Swapping the embedding model on 3,672 BEIR queries: what the average hides

[rank-v4](../rank-v4/README.md) measured four retrieval changes against a BM25 baseline. This one asks the question people actually face: the index stays, the chunking stays, and only the embedding model changes. Baseline: the rank-v4 dense arm, all-MiniLM-L6-v2 in quint8. Four swaps, from the smallest to the biggest:

| Swap | Recall@10 before → after | First result changed | First judged hit moved down | Left the top 3 |
|---|---|---|---|---|
| Same model, fp32 instead of quint8 | 0.504 → 0.503 | **363** | 388 | 96 |
| MiniLM-L6 → MiniLM-L12 (one size up, same family) | 0.504 → 0.501 | 1,122 | 558 | 232 |
| MiniLM-L6 → bge-small-en-v1.5 (another family, same size) | 0.504 → 0.488 | 1,494 | 429 | 185 |
| MiniLM-L6 → mpnet-base (the upgrade) | 0.504 → 0.523 | 1,339 | 518 | 212 |

"First result changed" counts queries whose top document is a different one after the swap, over all 3,672 queries. "Moved down" and "left the top 3" are counted, as in rank-v4, only over the queries whose set of judged hits in the top 10 is identical before and after, so they are movement the recall metric cannot see. Per-corpus lines, mean top-10 overlap and MRR are in [results.txt](results.txt).

![Same 3,672 BEIR queries, four embedding-model swaps](chart.svg)

## The line that matters

The first row is not a model change. It is the same weights, the same tokenizer and the same pooling, run in fp32 instead of 8-bit. Recall@10 moves by -0.001 and 363 queries get a different first document. Anyone who switched inference runtime, hardware or quantization and saw "no change" in their eval has seen this number without knowing it.

## Correction, December 26, 2026

ArguAna's queries are also documents in its collection, so most of them retrieve their own text. In the baseline, 1,258 of its 1,401 queries have it in first place. It is never judged relevant. [How it was found](../rank-v4/README.md#correction-december-26-2026)

These are the counts after dropping it from both lists. The saved lists hold 20 documents, so the next one fills the place. The other four corpora don't change.

| Swap | Recall@10 before → after | First result changed | First judged hit moved down | Left the top 3 |
|---|---|---|---|---|
| Same model, fp32 instead of quint8 | 0.511 → 0.509 | **579** | 397 | 98 |
| MiniLM-L6 → MiniLM-L12 | 0.511 → 0.512 | 1,729 | 580 | 236 |
| MiniLM-L6 → bge-small-en-v1.5 | 0.511 → 0.493 | 2,220 | 438 | 176 |
| MiniLM-L6 → mpnet-base | 0.511 → 0.530 | 2,037 | 527 | 215 |

The repeated text usually held first place before and after a swap, which hid the changes right below it. More first results change than we published: 579 instead of 363 for the same model in fp32. MiniLM-L12 now raises recall by 0.001 instead of lowering it by 0.003. With mpnet-base, 588 first hits moved up. The conclusion holds: a small move in the average hides many individual changes. The text, table and chart above keep the published counts. From the repository root, `python research/without_own_text.py` repeats this recount offline.

## Replay locally

From research/rank-v5. The first command reads only the frozen rankings and needs the standard library (Python 3.11+).

    python score.py                      # compare with results.txt
    python -m pip install -r requirements.txt
    python run.py <data_dir>             # downloads the four models, writes <corpus>.json

`<data_dir>` holds the five BEIR zips from the public BEIR bucket; their SHA-256 are in [DATA-SHA256](DATA-SHA256), the models' in [MODELS-SHA256](MODELS-SHA256). Query ids, judged documents and the baseline rankings are read from `../rank-v4`. The full run took about 116 minutes on an Apple M2 with 8 GB; mpnet on FiQA (57,638 documents) is the long part.

## Protocol

- Corpora and queries: exactly rank-v4's (SciFact 300, NFCorpus 323, ArguAna 1,401, SCIDOCS 1,000, FiQA 648).
- Baseline: rank-v4 `dense`, all-MiniLM-L6-v2 ONNX quint8, masked mean pooling, L2 normalization, float64 cosine, 128 tokens, title + space + body.
- Arms, same pipeline with the model changed: all-MiniLM-L6-v2 fp32 (`onnx/model.onnx`), all-MiniLM-L12-v2 quint8, all-mpnet-base-v2 quint8, bge-small-en-v1.5 (Xenova `model_quantized.onnx`, CLS pooling as its card prescribes, no query instruction). All at 128 tokens for parity; mpnet and bge accept longer inputs.
- Measure, per arm and corpus: recall@10 and MRR@10 for baseline and arm; among queries with an unchanged judged-hit set at 10, first judged hit later (down) or earlier (up) and crossings of position 3; over all queries, first returned document changed and mean top-10 overlap.

## What this does and does not show

- It shows how much individual rankings move under swaps that an average at 10 reports as small, and that the smallest possible swap (quantization only) is not zero.
- It does not say which model is better. Recall goes up for some swaps and down for others; the point is the per-query movement either way.
- One machine (arm64). Quantized kernels differ across CPUs, so near ties can flip elsewhere, while the frozen `<corpus>.json` files replay exactly with `score.py`.
- BEIR judgments are incomplete; a "lost" judged hit may be replaced by an unjudged relevant document. That cuts both ways and does not change the counts of movement.
