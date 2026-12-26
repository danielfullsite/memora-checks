# Test retrieval after adding a reranker

**Symptom.** You added a cross-encoder or a bi-encoder reranker on top of your first-stage retriever. Recall@k did not change. You expected that, since the reranker only reorders the same k documents. Yet some answers got worse.

**Why Recall@k cannot see it.** A reranker that reorders the same top k keeps Recall@k identical by construction. What changes is the position of the right document inside those k. If your prompt takes the top 3, a document that moved from position 2 to position 5 is gone from the model's view, and Recall@10 says nothing happened.

**How often it happens.** On 3,672 BEIR queries across five corpora, reranking the same BM25 top ten with a cross-encoder (ms-marco-MiniLM-L6-v2) moved the first judged hit down on 495 questions and up on 818; 214 questions lost their last judged hit from the top three and 405 gained one. A bi-encoder reranker did the same: 485 down, 220 out of the top three. Protocol and frozen rankings: [`research/rank-v4`](../../research/rank-v4/README.md).

**Correction, December 26, 2026:** in one of the five datasets, ArguAna, most queries retrieve their own text, which takes one of the three places. Without it, the reranker loses **182** of 1,500 hits and gains 386, and the embedding change loses **323** of 1,799 and gains 376. Thanks to John6666, who [found it](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Details](../../research/rank-v4/README.md#correction-december-26-2026)

**Procedure.**

1. Label your questions with the stable ID of the document that should come first.
2. Record the ranked top k per question without the reranker, in the [ranked format](../../examples/ranked/): one JSON line per question with `id`, `relevant` (the list of expected source IDs) and `retrieved` (the ranked list). Your own field names work with `--fields id=query_id,relevant=gold,retrieved=ids`. Save as `before.jsonl`.
3. Enable the reranker.
4. Record the same questions as `after.jsonl`.
5. Compare at the depth your prompt actually uses:

   ```sh
   python examples/ranked/ranked_diff.py before.jsonl after.jsonl --k 3 --format csv
   ```

   Each row names the question, its status, and the rank of the first relevant document before and after. Exit 1 lists the questions whose relevant document left the top 3.

**What to do with it.** Keep the reranker if the questions it helped matter more than the ones it hurt, and know which are which. Consider passing more documents to the model when the reranker demotes relevant ones past your cutoff. Either way the decision is now about named questions, not about an average that did not move.

**Scope.** Ordering of the same candidates. The benchmark used MiniLM-size models and BEIR's incomplete judgments; LLM rerankers were not measured.
