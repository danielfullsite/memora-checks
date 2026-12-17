# Proposed offline gate for Anondevnet/audit-rag-assistant#1

Tested against 3e84e0b34821fe6dfd6b3b6c56209764eff77b31. Apply from a clean checkout of that project with git apply --check and then git apply. Follow its development installation, run pytest, and run the offline CI harness with hashing, token and extractive as in its existing workflow.

The baseline is the committed hashing-token.json. The job checks the aggregate policy using Python even if no third-party action is enabled. Optional per-query rank checking uses a pinned action maintained by Memora. No change to gold IDs. This proposal was developed with AI assistance. No upstream adoption is implied.
