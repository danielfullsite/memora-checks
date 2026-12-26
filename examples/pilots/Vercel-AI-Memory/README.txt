Proposed exercise for Vercel-AI-Memory
https://github.com/mongodb-developer/vercel-ai-memory/issues/22
Synthetic local comparison only. No project or platform was run.
Group results by tier. Add separate assertions for tenant isolation and expiry before using any metric as a gate. These toy rows only check expected IDs.
Each line has a query id, relevant source IDs and ranked retrieved IDs.
Run inside this folder with memora-checks 0.1.14. Exit 1 is expected when a source drops out.

memora-checks before.jsonl after.jsonl --k 1
recall@1: 1.0 before, 0.3333 after (3 questions)
2 worse, 0 better, 0 mixed, 0 lower
  WORSE semantic-rephrase: lost s2 (rank 1 -> rank 2)
  WORSE episodic-expiry: lost e2 (rank 1 -> not returned)

memora-checks before.jsonl after.jsonl --k 2
recall@2: 1.0 before, 0.6667 after (3 questions)
1 worse, 0 better, 0 mixed, 1 lower
  WORSE episodic-expiry: lost e2 (rank 1 -> not returned)
  LOWER semantic-rephrase: still found s2 (rank 1 -> rank 2)
