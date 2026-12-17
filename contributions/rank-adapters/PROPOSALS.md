# Suggested maintainer notes · drafts only

## Oncall Assistant #104

Your edit simulation suggests a useful intermediate signal before a passage drops out of the retrieval window. Would a local diff of first-hit positions on the tuning split help when reviewing ADR edits? I prototyped a converter that reads the existing summary, checks its denominator and preserves the extra same-document slots. It skips held-out and unanswerable rows. I tested the 62 tuning labels using simulated ranks only. I maintain Memora and used AI assistance. If useful I can propose a small structured export so the diff need not parse display text.

## Advanced RAG Strategies #9

The existing evidence scorer already captures coverage. Would a report-only diagnostic for first matching chunk position be useful? A two-quote answer can retain both quotes while one moves beyond the prompt budget. I prototyped a separate check per quote so a chunk containing both gets credit twice without inventing a second rank. I used your two datasets with synthetic orderings and haven't run the models. I maintain Memora and used AI assistance. I would keep the current gate policy unchanged.
