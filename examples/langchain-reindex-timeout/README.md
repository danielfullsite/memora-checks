# Check for obsolete RAG chunks after an interrupted reindex

A successful refresh is not evidence that all retired chunks disappeared. This small, local example reproduces the scenario reported in [LangChain issue #42502](https://github.com/langchain-ai/langchain/issues/42502). Credit to the original reporter and the contributors working on a fix. It is an independent release-check example, not a LangChain patch.

## Run locally

Python 3.12; tested using langchain-core 1.9.5. The included dependency lock describes the tested environment; install in your own virtual environment. Installation downloads public packages, but the actual evaluation disables tracing and rejects outbound socket connections. No API key, model calls or account required.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lock.txt
python matrix.py
```

The baseline indexes a retired manual revision and refreshes to a current revision. An independent candidate inserts a simulated embedding timeout during a mixed refresh, then performs the same final successful refresh. The fixtures use deterministic embeddings and fictional text. The report compares the actual top-two retrieval IDs, not just the indexing return value.

The reviewed contract requires `manual-v2` and forbids `manual-v1`. Both paths return the current document at rank one, so Hit@2 remains unchanged.

| Path | Healthy retrieval | After interrupted refresh | Memora decision |
|---|---|---|---|
| sync incremental | v2 | v2, v1 | BLOCK |
| sync scoped_full | v2 | v2, v1 | BLOCK |
| async incremental | v2 | v2, v1 | BLOCK |
| async scoped_full | v2 | v2, v1 | BLOCK |

The healthy controls pass 4/4. On version 1.9.5 all four fault cases leave the retired chunk retrievable, so Memora blocks for forbidden revision. The script verifies consistency between the observed retrievals and decision; on a fixed build the candidate may pass. The example does not evaluate a generated answer, prove a vulnerability in a real deployment, or automatically enforce a production gate.

`integrity.py` is copied byte-for-byte from Memora Checks commit `8b8d70ec2667bf69a23a7ffc7b6756a0cf285a32`, `python/memora_checks/integrity.py` (Apache-2.0). Keep the reviewed source labels independent of the tested index and capture the actual context if your application adds post-retrieval transformations. Use anonymous IDs in any shared result.
