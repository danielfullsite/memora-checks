Proposed synthetic exercise for Vault-Zeta
https://github.com/getkcoin-alt/vault-zeta/issues/5

Use a fictional policy with two versions and two different teams. For the second query assume only team A is applicable. Both sources are synthetic and public. At k=2 recall recovers but the wrong item still leads. Check the first hit separately. This does not prove scope isolation or answer quality.

Reference output from memora-checks 0.1.14. Exit 1 denotes an expected loss. No live project was run.

memora-checks before.jsonl after.jsonl --k 1
recall@1: 1.0 before, 0.0 after (2 questions)
2 worse, 0 better, 0 mixed, 0 lower
  WORSE stale: lost current (rank 1 -> rank 2)
  WORSE conflict: lost team-a (rank 1 -> rank 2)

memora-checks before.jsonl after.jsonl --k 2
recall@2: 1.0 before, 1.0 after (2 questions)
0 worse, 0 better, 0 mixed, 2 lower
  LOWER stale: still found current (rank 1 -> rank 2)
  LOWER conflict: still found team-a (rank 1 -> rank 2)
