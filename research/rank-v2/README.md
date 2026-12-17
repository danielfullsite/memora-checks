# Memora • When Recall@10 misses a rank regression

2026-12-17 · v2 · [SciFact](https://aclanthology.org/2020.emnlp-main.609/) and [NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) via [BEIR](https://github.com/beir-cellar/beir). Cite the original corpora and BEIR when reusing the data. Original text stays with the providers.

Python 3.11+ standard library. Run in this directory.

    python benchmark.py --offline
    python benchmark.py
    python verify.py
    sha256sum -c SHA256SUMS

Offline mode scores the saved rankings. The second command downloads both source ZIPs, validates SHA-256 and recomputes the rankings. The third independently checks the headline counts against test judgments. On macOS use shasum -a 256 -c SHA256SUMS. Compare stdout of either benchmark command to results.txt.

All 300 + 323 test queries with positive judgments. Lowercase ASCII alphanumeric tokens, distinct query terms, title and text once, no stemming. BM25 k1=1.2, IDF ln((N+1)/(df+0.5)), b=0.75 vs b=0. Return up to 20 positive-scoring documents in descending score, tied by ascending string ID. Qrels > 0 are binary positives. Recall is the fraction of known positives retrieved per query, averaged over all test queries for before/after.

same_hits requires exactly the same nonempty set of positives in both top-k lists. down/up count later/earlier first relevant ranks in that subset. lost3/gained3 count crossings of the top-three cutoff within that same subset. At k=10, 57/389 moved down and 37/389 moved up. 13 lost the last positive in the top three and 7 gained one. This isolates rank changes and excludes swaps between equally many distinct positives. No answer generation, confidence claims or production incidence estimates. See results.txt for all cutoffs.
