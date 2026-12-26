# I upgraded six RAG libraries by two years and asked the same questions again

**Nothing got reliably worse. In three of the six, not one question changed. In the other three, 68 questions gained their source and 31 lost it. Even the upgrade that gained the most lost 18.**

An average hides that. LanceDB's score on scientific claims went from 214 to 231 of 300. That is a real gain, and inside it are 8 questions that lost a source from the first five results. One of the eight still has two other accepted sources there.

The biggest surprise was on the old side. With its old default, Chroma could miss the single closest document, and which questions it missed changed every time the index was rebuilt.

## What I did

I ran the same `pip install` as if it were 1 January 2025 and again as of 25 December 2026, asked both the same questions over the same documents, and checked whether the source was in the first five results. Defaults everywhere. Versions, questions and rules were [written down before the first result](plan/PLAN.md).

- **Questions:** 300 scientific claims ([SciFact](https://github.com/allenai/scifact)), 300 English questions ([SQuAD](https://github.com/rajpurkar/SQuAD-explorer)), 300 Spanish ones ([XQuAD](https://github.com/google-deepmind/xquad)), and the English ones again over whole articles for the three libraries that cut documents.
- **Runs:** three per version, each with a new index. A question is *lost* only if all three old runs had its source and no new run does. *Found* is the reverse.

## Results

*Before* and *after* count the questions with a source in the first five results.

| Library | Questions | Before | After | Lost | Found | p |
|---|---|---|---|---|---|---|
| LanceDB | Science claims | 214 | 231 | 8 | 25 | 0.005 |
| | English | 278 | 282 | 8 | 12 | 0.50 |
| | Spanish | 293 | 294 | 2 | 3 | 1.00 |
| Haystack | Science claims | 221 | 222 | 5 | 6 | 1.00 |
| | English | 275 | 279 | 3 | 7 | 0.34 |
| | English, whole articles | 255 | 260 | 1 | 6 | 0.13 |
| | Spanish | 294 | 292 | 3 | 1 | 0.63 |
| Chroma | Science claims | 212 to 217 | 225 | 0 | 6 | 0.03 |
| | English | 252 to 256 | 260 to 261 | 1 | 0 | 1.00 |
| | Spanish | 212 to 214 | 218 | 0 | 2 | 0.50 |
| LangChain | All four sets | same | same | 0 | 0 | |
| LlamaIndex | All four sets | same | same | 0 | 0 | |
| txtai | All three sets | same | same | 0 | 0 | |

Every set has 300 questions. Chroma shows a range because its three runs differ. A question that came and went between runs of the same version is in neither column.

p is a sign test on lost against found. Two rows are below 0.05, but I ran 21 comparisons. Corrected for that, LanceDB's is about 0.1, so read its gain as likely, not proven. Chroma's gain has better evidence, in the next section.

## What moved, and why

Every lost question was checked, switching one old behaviour back at a time until the change disappeared.

### Chroma 0.6.0 to 1.5.9: one search setting

The embeddings are the same in both versions. What changed is `ef_search`, how hard the index looks before it answers. Its default went from 10 to 100 in 0.6.3 ([the change](https://github.com/chroma-core/chroma/pull/3436)).

- **Missed sources:** on the English questions, exact search finds 261 of 300. The old version found 253, 252 and 256 in three builds of the same index. The new one finds 261, 260 and 260.
- **Not the same ones each time:** "What does it mean for a knot to be considered indecomposable?" has its answer in the closest paragraph of all. The old version missed it in two builds out of three.
- **Proof of cause:** the old version with `hnsw:search_ef` set to 100 finds 261 too.
- **More documents, more misses:** the old version returned 98% of the true first five with 240 documents, 96% with 2,067 and 92% with 5,183. The new one stays above 99% in all three.
- **The one lost question was luck.** Its source is really seventh. The old search skipped closer paragraphs and let it into the first five.

A collection written by 0.6.0 and opened with 1.5.9 already uses the new value: 9 more English questions found, none lost.

### LanceDB 0.17.0 to 0.42.1: full-text search now stems words

Since 0.23.0 a text index cuts words to their stem, drops common words and removes accents unless you say otherwise. Since 0.24.0 it also uses a different engine.

- **40 found.** Two of them were errors before: the old search raised a syntax error on claims with signs such as `(+)-`.
- **18 lost.** "How many US presidents are alumni of the school?" went from rank 2 to 8. The word "presidents" is in 7 paragraphs. Its stem also matches "president" and "presidency", and is in 83, so it no longer points to the right one.
- **Proof of cause:** with `stem=False, remove_stop_words=False, ascii_folding=False`, all 18 come back. The price is that 4 others are lost and only 17 are found, not 40.

There is no free choice here. Test both on your own questions.

### Haystack 2.8.0 to 3.6.0: a scoring bug was fixed

In the old in-memory BM25, a document got points for query words it did not contain. That was [reported](https://github.com/deepset-ai/haystack/issues/12894) and fixed in 3.3.0, and the release notes say so. The new version also keeps one-letter words.

- **20 found, 12 lost.** "What did Luther consider faith to be?" went from rank 2 to 6. Paragraphs with "did", "consider" and "to" now pass the one that says faith was a gift from God.
- **Proof of cause:** with those two behaviours put back, the new version puts every expected source back at its old rank in all four sets.

A correct fix still moves questions.

### LangChain, LlamaIndex and txtai: nothing

BM25 in LangChain 0.3.13 to 0.4.2, LlamaIndex 0.12.9 to 0.14.26 and txtai 8.1.0 to 9.16.0: no question lost, none found, in any set. Some documents further down swapped places. The default splitters of LangChain and LlamaIndex did not change the outcome either.

## Two new installs failed before any search

Both were already reported by others, and both have a workaround.

- **Chroma:** `pip install chromadb` now brings `tokenizers` 1.0, and the default embedding function stops with an `AttributeError` ([issue](https://github.com/chroma-core/chroma/issues/8097)). Install `"tokenizers<1"` with it.
- **LlamaIndex with uv:** the default sentence splitter fails because NLTK refuses files that `uv` installed as hard links ([issue](https://github.com/nltk/nltk/issues/4034)). Use `uv pip install --link-mode copy`.

## If you use one of these

- **Chroma before 0.6.3:** set `hnsw:search_ef` to 100 or upgrade.
- **LanceDB before 0.23.0:** expect different text results after the upgrade, and pick stemming on purpose.
- **Haystack before 3.3.0 with the in-memory store:** expect small changes in keyword results.

## Limits

- This is retrieval only. I did not check generated answers.
- Five of the six were tested on keyword search. Chroma used one small embedding model, all-MiniLM-L6-v2.
- The collections are small, from 240 to 5,183 documents. In old Chroma, misses grew with the collection.
- Libraries whose defaults need a paid key, or a model from Hugging Face, are not here. Hugging Face was blocked on the machine I used. That leaves out Open WebUI, LightRAG and Mem0, among others.
- "Lost" means out of the first five. Many are still in the first ten.
- SQuAD and XQuAD share articles, so their rows are not independent.

## Run it on your own project

Save what your search returns before and after a change, then list the questions that lost their source. Any script can do it. I used [Memora Checks](https://github.com/danielfullsite/memora-checks), which I make. It is free, open source and runs locally:

```python
from memora_checks import record

questions = {"What is the refund window?": ["returns-v2"]}
record("before.jsonl", questions, lambda q: [hit.id for hit in my_index.search(q, limit=10)])
```

```sh
pip install memora-checks
memora-checks before.jsonl after.jsonl --k 5
```

If your index is approximate, save several runs per version in two folders and compare the folders. Two single runs of old Chroma, with nothing changed between them, already name 6 lost questions.

[Scripts and exact steps](REPEAT.md) · [Every lost question](results/lost.jsonl) · [Every package version](locks)

*An AI assistant ran the comparisons and drafted this text. I reviewed it before publishing.*
