One data point for R1–R4. In the first 80 clean support_dialogs.csv rows I counted 80 distinct questions but only 16 answer groups of five after stripping mock score markers. In a counterfactual where the correct group is always retrieved first and ties have a fixed order, source-ID hit@1 is 20%, hit@3 60%, hit@5 100%, and MRR 0.4567. These are simulated ranks, not embedding measurements or results on the full Gold set.

R1: For a plumbing check, require 100% ID round-trip coverage, report self-hit@5 and MRR and collect an initial pinned run before enforcing a semantic threshold. A fixed tie order can hide at k=5. Track paraphrase misses separately.
R2: Keep 2 for invalid input and 3 for empty input. Reserve a new code (e.g. 4, subject to spec approval) for a completed check below policy. Until then report rank metrics only.
R3: Start at the end of the index stage, reopening the persisted index with the serving reader before promotion. Record model revision, corpus digest, k and tie rule with the report.
R4: Check all Gold IDs for round-trip integrity. Start a separate human-reviewed paraphrase set with near-neighbor contrasts and explicitly acceptable IDs. A hash split on record IDs alone can put siblings on both sides.

I work on Memora and used AI assistance for this analysis. No dependency or repository changes proposed.
