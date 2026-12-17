# Rank regressions across three retrieval pipelines

[English benchmark](https://memora.services/benchmarks/recall-at-k.html#vector) · [Español](https://memora.services/es/benchmarks/recall-at-k.html#vector)

This extension uses the same [BEIR queries and judgments](../rank-v2/README.md) as v2. The comparison baseline is the first BM25 run (b=0.75), not the alternate length setting. Use one corpus at a time. These comparisons share queries and cannot be added as distinct users or independent samples.

## Replay locally

From research/rank-v3, run the following with Python 3.12. The first command reads only the saved rankings and uses the standard library. The remaining commands reproduce retrieval on CPU, downloading the two original BEIR archives and a pinned quantized model with SHA-256 validation. Run in a fresh virtual environment. To rebuild BM25 too, first follow the v2 instructions.

    python score.py
    python -m pip install -r requirements.txt
    python run.py
    python score.py

Compare the printed output with results.txt. Per corpus the two arrays are [macro recall@10, MRR@10] for baseline and candidate. Misses contribute zero reciprocal rank. Rankings are frozen for exact offline replay. CPU kernels, floating-point precision and quantization can change near ties across machines.

## Retrieval protocol

- Dense: [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) ONNX quint8 AVX2, masked mean pooling, L2 normalization, exact cosine scan over all documents. Title, space, then body. Queries encoded separately. At most 128 tokens including special tokens. Groups of 32 in sorted ID order, padded to the batch maximum.
- Hybrid: reciprocal rank fusion of the first 20 BM25 and dense hits each. Sum 1/(60 + rank), starting at rank 1. Absent documents contribute zero for that channel. Ties resolved lexicographically by string ID.
- Rerank: preserve up to ten original BM25 candidates and order them by the same dense cosine score. This isolates ordering with a fixed candidate set. It uses a bi-encoder, without a cross-encoder or LLM. Recall@10 equality in this arm follows from the design.

For each pair, keep only queries with exactly the same nonempty positive ID set at 10. Count later and earlier first positives and crossings of position 3. Questions outside that subset are still included in macro recall and MRR. Denominators vary across arms. A move out of the top three means no judged hit would remain if only three whole documents were passed along. Incomplete labels, truncation and the hypothetical cutoff limit interpretation. We did not evaluate generated answers.

To cross-check the fixed-candidate arm, run `python export_ci.py` in a clean directory containing this experiment. Run `node /path/to/memora-action/cloud/cli/release.js --ranked --json baseline.json candidate.json` using Memora Action v0.2.0. Exit 1 is expected because 86 of 623 first hits moved down.
