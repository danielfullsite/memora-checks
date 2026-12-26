Proposed synthetic exercise for WARM
https://github.com/writerslogic/warm/issues/41

Compare warmed post-update retrieval with a cold reopen of the same durable state. Use fixed seed 41 for a real run. Capture route and latency per query separately. These two hand-built examples test the reporting rule only. They cannot establish latency percentiles or reproduce a storage bug.

Reference output from memora-checks 0.1.14. Exit 1 denotes an expected loss. No live project was run.

memora-checks before.jsonl after.jsonl --k 1
recall@1: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE updated-after-reopen: lost new (rank 1 -> not returned)

memora-checks before.jsonl after.jsonl --k 2
recall@2: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE updated-after-reopen: lost new (rank 1 -> not returned)
