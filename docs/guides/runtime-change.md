# Test retrieval after changing the runtime, the hardware or the quantization

**Symptom.** Nothing in your code changed. You moved the embedding service to another machine, upgraded the inference library, switched from the fp32 weights to the int8 export (or back), or let a vendor do one of those for you. The model name is the same. A few users say a question that used to work now brings up the wrong document.

**Why the average did not warn you.** The same weights in a different precision give vectors that differ in the third or fourth decimal. For most questions that changes nothing. For the questions where two documents were nearly tied, it flips the order, and the first document a user sees is a different one. On 3,672 BEIR queries, swapping the 8-bit ONNX file of all-MiniLM-L6-v2 for the fp32 file of the same model moved Recall@10 from 0.504 to 0.503 and changed the first returned document on 363 queries; among the queries whose set of judged hits did not change at all, 388 had their first hit pushed down and 96 lost it from the top three. The per-corpus lines are in [`research/rank-v5/results.txt`](../../research/rank-v5/results.txt) and `score.py` there replays them offline.

**Correction, December 26, 2026:** in one of the five datasets, ArguAna, most queries retrieve their own text, which usually holds first place before and after the change. Without it, Recall@10 moves from 0.511 to 0.509 and the first returned document changes on **579** queries instead of 363. Among the queries whose set of judged hits did not change, 397 have their first hit pushed down and 98 lose it from the top three. [Details](../../research/rank-v5/README.md#correction-december-26-2026)

**Procedure.**

1. Keep a fixed set of 20 to 200 questions with the stable ID of the source each should find, in the repo. If you do not have one, `memora-checks seed queries.jsonl --out questions.txt` picks the most asked from a log, with no model.
2. Before the move, record the ranked results once on the old runtime with [`record`](../../python/README.md#compare-two-versions-of-your-retriever) or your own export, and commit the file. This is the baseline; a runtime change has no code diff, so this file is the only thing that remembers the old behaviour.
3. After the move, record the same questions in the same order on the new runtime.
4. Compare:

   ```sh
   memora-checks before.jsonl after.jsonl --k 5
   ```

   Exit 1 names each question whose source left the top k. `lower` lists the ones where it only moved down; they are shown and do not fail.
5. If the move was deliberate and the losses are accepted, save the new file as the baseline. If it was not deliberate (a vendor upgrade, a new node in the pool), the list is your bug report.

**What usually comes out.** Most flips are near ties: two documents from the same source, or two revisions of the same page. Those are label problems or deduplication problems that the old runtime was hiding. A flip to an unrelated document is rarer and worth a look at the vectors themselves.

**Make it permanent.** Record on every deploy, not only on code changes, and keep `--same model,index` in the command so two files from different indexes are never compared by accident.

**Scope.** This checks which sources come back and in what order with the [ranked comparison](../../examples/ranked/). It does not measure the generated answer.
