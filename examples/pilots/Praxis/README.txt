Proposed exercise for Praxis
https://github.com/sparkplug604/praxis/issues/1
Synthetic local comparison only. No project or platform was run.
After rollback, the stable source should remain visible. A hint can displace an approved source. Review provenance separately.
Each line has a query id, relevant source IDs and ranked retrieved IDs.
Run inside this folder with memora-checks 0.1.14. Exit 1 is expected when a source drops out.

memora-checks before.jsonl after.jsonl --k 1
recall@1: 1.0 before, 0.0 after (2 questions)
2 worse, 0 better, 0 mixed, 0 lower
  WORSE rollback: lost stable (rank 1 -> not returned)
  WORSE hint: lost approved (rank 1 -> rank 2)

memora-checks before.jsonl after.jsonl --k 2
recall@2: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 1 lower
  WORSE rollback: lost stable (rank 1 -> not returned)
  LOWER hint: still found approved (rank 1 -> rank 2)
