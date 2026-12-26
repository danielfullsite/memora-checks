# Test retrieval after a reindex

**Symptom.** You rebuilt the index, or updated a batch of documents, and a question that used to return the current policy now returns the old version, or a document that was deleted comes back.

**Why this happens.** Reindexing is where stale chunks survive: an interrupted job leaves old vectors next to new ones, a changed document keeps its old chunks under a new ID, a deletion is applied to the source but not to the index. A [LangChain `index()` timeout](../../examples/langchain-reindex-timeout/) is one documented path; there are others in every framework. The average retrieval score barely moves, because most documents did not change.

**Procedure.**

1. Keep a set of questions whose expected answer is a document that changes often (policies, prices, schedules), labelled with `doc-key:revision`. Add two or three questions whose correct behaviour is to return nothing, labelled `null`.
2. Before the reindex, record the first retrieved ID per question as `baseline.json`.
3. Reindex.
4. Record again as `candidate.json`, same questions, same order.
5. Compare:

   ```sh
   memora-checks baseline.json candidate.json --max-regressions 0
   ```

   A question whose `actual` moved from `returns-v2` to `returns-v1` is a stale chunk. A `null` question that now returns a document is a deletion that did not propagate.

**Frameworks.** The [LangChain and LlamaIndex notebooks](../guide.md#test-stale-retrieval-after-reindexing-in-langchain-or-llamaindex) and the [Haystack example](../../examples/haystack/) record the retriever without changing it. The [Qdrant and Chroma adapters](../../examples/adapters/) work on the store directly.

**Make it permanent.** Run step 5 as the last step of the reindex job. If it exits 1, keep serving from the previous index.

**Scope.** First result, or top k with the [ranked comparison](../../examples/ranked/). Generated answers are not measured.
