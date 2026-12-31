# Guides, by the change you are about to make

Each guide is the same five-step procedure applied to one kind of change. Pick the one that matches what you are doing; each takes about ten minutes the first time and runs in seconds after that.

| You are about to | Guide |
|---|---|
| Swap the embedding model | [Test retrieval after changing the embedding model](embedding-model-change.md) |
| Change anything behind a LangChain retriever | [Test a LangChain retriever after changing the embedding model](langchain-retriever.md) |
| Change anything behind a Qdrant collection | [Test a Qdrant retriever after changing anything behind a collection](qdrant-retriever.md) |
| Reindex, or update documents in the index | [Test retrieval after a reindex](reindex.md) |
| Change chunk size or chunking strategy | [Test retrieval after changing chunking](chunking-change.md) |
| Add or swap a reranker | [Test retrieval after adding a reranker](reranker-change.md) |
| Show the result on each pull request, to the whole team | [A comment on each pull request](pr-comment.md) |
| Add that comment from the GitHub website, with nothing to install | [The GitHub Action](github-action.md) |
| Move to another runtime, machine or quantization of the same model | [Test retrieval after changing the runtime](runtime-change.md) |

The common procedure: freeze a set of questions with their expected source IDs, save what your search returns before the change, save it again after, and compare both files question by question. The comparison, not the average, tells you which questions broke.
