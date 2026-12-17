# Detect rank drops when recall stays flat

Two independent experiments for maintainers. No upstream endorsement or new service required. Copy ranks.py into a private working directory. Keep raw reports and the two converted files private. Hashes are stable identifiers, not a privacy guarantee. Save the reviewed reference once and generate the candidate only after the change.

## Oncall Assistant · document edits

[Discussion #104](https://github.com/Sandeep-RN/oncall-assistant/issues/104) · reviewed 264389d55519875a3889beb0bd909f8f8e81cf12. From the configured project root with the index and model already available, set ADAPTER to the absolute path of ranks.py.

```sh
python -m app.evals.retrieval > before.txt &&
python "$ADAPTER" oncall before.txt > baseline.json
# Rebuild the index after the document edit. Keep model and settings fixed.
python -m app.evals.retrieval > after.txt &&
python "$ADAPTER" oncall after.txt > candidate.json
```

Use the same reviewed questions file for both runs. This reads the normal tuning summary only. It excludes held-out and unanswerable cases, preserves the extra same-document slots, and checks parsed counts. It captures the first acceptable section's rank, not all returned sources. Keep the existing refusal and minimum-recall checks. The input is human-readable text, so rerun adapter tests if the renderer changes.

## Advanced RAG Strategies · quote ranking

[Retrieval stage #9](https://github.com/EarthlingOllie/advanced-rag-strategies/issues/9) · reviewed 90787ba5cd825a08631d865cf48af8511f854022. The existing gate already checks evidence coverage. For one dataset and strategy, compare two complete retrieval logs in the project's Inspect environment. Set k to the same retrieval budget in both runs.

```sh
uv run python "$ADAPTER" evidence before.eval --k 5 > baseline.json
uv run python "$ADAPTER" evidence after.eval --k 5 > candidate.json
```

Also accepts decoded Inspect JSON. Each non-negative reference quote is a separate check. Two quotes in one chunk can both be at rank one. Dataset hash changes require fresh review. Keep native validation, dataset completeness checks and the quality stage. This diagnostic weights quotes equally, not questions. Review failures manually before introducing a stricter merge policy.

## Optional step after export

Use Bash and Node 22+. Start on a manual workflow. The action fails if a first hit moves down or disappears. PASS can include existing misses.

```yaml
- name: Compare first-hit positions
  uses: danielfullsite/memora-action@4bac9feaa741154eba9fc3ba747c6ee8ed57b513
  with:
    baseline: baseline.json
    candidate: candidate.json
```

Run `python -m unittest` in this directory. In local simulations using upstream labels and synthetic rankings, identical inputs passed and a single rank drop failed in each group (62 tuning questions, 27 generated quotes, 21 handbook quotes). No live model or production index was evaluated. Native Inspect binary decoding still needs a real log test.
