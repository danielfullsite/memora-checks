# Test retrieval after changing the embedding model

**Symptom.** You replaced the embedding model (a new provider, a newer version of the same model, a smaller model for cost) and the aggregate numbers look the same or better. Some users report that specific questions now return the wrong document.

**Why the average did not warn you.** A model swap changes the neighbourhood of every vector. Hundreds of questions move: some gain the right document, some lose it. Recall@k and MRR sum both directions into one number, and the gains and losses often cancel. On 3,672 BEIR queries, replacing all-MiniLM-L6-v2 with all-mpnet-base-v2 raised Recall@10 from 0.511 to 0.530. Among the queries whose set of judged hits did not change at all, 527 had their first hit pushed down and 588 had it move up. The counts are in [`research/rank-v5`](../../research/rank-v5/README.md#correction-december-26-2026).

**Correction, December 26, 2026:** this page used to cite 869 questions (385 down, 484 up). That count came from replacing keyword search with embeddings, not from swapping one embedding model for another. The figures above come from a model swap and leave out the ArguAna queries' own text, which most of them retrieve.

**Procedure.**

1. Pick 20 to 200 questions you are allowed to test, each with the stable ID of the document that should come first (`doc-key:revision`), or `null` when the right behaviour is to return nothing. Keep this file in the repo; it is your baseline set.
2. With the old model still in place, run the questions and record the first retrieved ID per question in the paired format (`question`, `expected`, `actual`). Use the [Qdrant or Chroma adapters](../../examples/adapters/), the [`collect`](../../python/README.md) callback, or your own export. Save as `baseline.json`.
3. Re-embed with the new model into a separate collection or namespace. Never overwrite the old vectors until step 5 passes.
4. Run the same questions, same order, same labels, against the new collection. Save as `candidate.json`.
5. Compare:

   ```sh
   memora-checks baseline.json candidate.json --max-regressions 0
   ```

   Exit code 0 means no question that was correct is now wrong. Exit 1 names each one that regressed. Fix the index, the chunking or the question set, and run step 5 again with the same baseline.

**What to do with the regressions.** Read them before fixing them. A question that regressed because the new model prefers a semantically closer but wrong document is a retrieval problem. One that regressed because the expected document was superseded is a label problem: update the label in a separate, reviewed change, not as part of the model swap.

**Make it permanent.** Put step 5 in CI or pre-commit with the recipe in the [main README](../guide.md#make-the-check-part-of-your-next-release). The baseline file changes only when you approve a new one.

**Scope.** This checks which document comes first, or which documents are in the top k with the [ranked comparison](../../examples/ranked/). It does not measure the generated answer.
