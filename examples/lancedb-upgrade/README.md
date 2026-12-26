# The score went up and 8 questions broke

The run in the picture on the front page. Full-text search in LanceDB, 0.17.0 against 0.42.1, default settings, 300 English questions from SQuAD over the same 2,067 paragraphs.

```sh
uvx memora-checks before.jsonl after.jsonl --k 5
```

It names 8 questions that lost their source and 13 that slipped but stay in the first five. 12 others gained theirs. The command ends with exit code 1, because something got worse.

Why it happened: since LanceDB 0.23.0 a text index cuts words to their stem unless you say otherwise. "Presidents" now also matches "president" and "presidency", so it no longer points to the right paragraph. With the old options back, all 8 return. That is a trade, not a bug: more questions were gained than lost. [Full report](../../reports/2026-12-two-year-upgrade/)

These two files are the first of three runs per version in that report, with the question text as the ID and the first 10 results. A few results in lower positions differ between runs. The same 8 questions are lost when all three runs are compared.

Questions and paragraph names: SQuAD 1.1 (Rajpurkar et al.), CC BY-SA 4.0. These two files are shared under the same license.
