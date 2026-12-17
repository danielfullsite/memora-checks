# Two independent retrieval checks

## Ribhu Labs Tuner

[Issue 188](https://github.com/Ribhu-Labs/tuner/issues/188) allows comments only. RIBHU.md is a suggestion for the human decision maker. No upstream file edits. Run `python ties.py /path/to/tuner/fixtures/support_dialogs.csv` at revision 54d759acf03a49e252d8355bd87597e1e2b5041c. The first 80 rows precede the deliberately corrupt examples. The toy ranking orders each answer group identically for its five questions. It illustrates ambiguity, without assuming their actual model ties.

## Food Finder

[Issue 57](https://github.com/gvarun17/food-finder/issues/57) · design prototype against b7d94d65c783288b825d60b29655ecfb4d06743b. Dependencies 13, 32 and 56 are pending. This consumes trusted validator results. It cannot infer filters or grounding from item IDs. Use the same frozen seed and evaluation set for both runs. The upstream plan calls for 100+ queries and per-language reporting. This prototype exercises the global L1/L2 policy only. Its small fixtures are synthetic.

Example gold.json

```json
[{"id":"q1","acceptable":["item1"]}]
```

Example run.json

```json
[{"id":"q1","retrieved":["item1"],"hard_filter_violations":0,"ungrounded_facts":0,"invalid_ids":0}]
```

Run `python food_gate.py gold.json run.json baseline.json` from this directory. Exit 0 passes, 1 fails quality, 2 indicates invalid input or output failure. The optional output path must be new. Review a passing reference before retaining it. Macro recall@10 uses distinct acceptable hits divided by the number of acceptable IDs per query. Duplicates consume ranks. Confirm this denominator with the maintainer before enforcement. MRR@10 is informational.

After a rebuild, use fresh validator data with `python food_gate.py gold.json fresh.json candidate.json`. Keep both output files private. For an optional stricter comparison on Bash and Node 22+ runners use this step after the Python check.

```yaml
- uses: danielfullsite/memora-action@4bac9feaa741154eba9fc3ba747c6ee8ed57b513
  with:
    baseline: baseline.json
    candidate: candidate.json
```

Run `python -m unittest -v`. Set MEMORA_CLI to the absolute path of cloud/cli/release.js from memora-action v0.2.0 to enable the integration assertion.
