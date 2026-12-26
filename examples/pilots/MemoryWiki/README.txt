Proposed exercise for MemoryWiki
https://github.com/MemoryWiki/MemoryWiki/issues/8
Synthetic local comparison only. No project or platform was run.
Require every reviewed ID at rank one. A green top-two report alone can hide a stale first result.
Each line has a query id, relevant source IDs and ranked retrieved IDs.
Run inside this folder with memora-checks 0.1.14. Exit 1 is expected when a source drops out.

memora-checks before.jsonl after.jsonl --k 1
recall@1: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE reindex: lost current (rank 1 -> rank 2)

memora-checks before.jsonl after.jsonl --k 2
recall@2: 1.0 before, 1.0 after (2 questions)
0 worse, 0 better, 0 mixed, 1 lower
  LOWER reindex: still found current (rank 1 -> rank 2)
