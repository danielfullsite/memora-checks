# Compare two Dify retrieval captures locally

The free [Memora Checks tool](https://marketplace.dify.ai/plugin/danielfullsite/memora_checks) v0.0.1 is now listed on Dify Marketplace; the [adapter source](../../integrations/dify/) remains public. Its upstream [submission](https://github.com/langgenius/dify-plugins/pull/4458) was merged. No account, API key, model or Dify installation is required to run these synthetic **file comparisons** from this checkout. This is not a live UI capture or an automatic deployment gate.

## See the hidden stale source

From repository root, use Python 3 (standard library only):

```sh
python3 examples/dify-capture/capture_pair.py examples/dify-capture/policy.json examples/dify-capture/corrected.json examples/dify-capture/stale.json
python3 examples/dify-capture/capture_pair.py examples/dify-capture/policy.json examples/dify-capture/corrected.json examples/dify-capture/corrected.json
```

Both comparisons preserve all three required sources (recall@2 = 1.0 → 1.0). The first is **BLOCK**: policy@2 is present, but obsolete policy@1 is also in shipping's first two results; no required ID is missing. The second is **PASS**. The same unchanged adapter policy calculates both decisions; the mapper only projects input. The original regression example also BLOCKs at unchanged aggregate recall (2/3 → 2/3). A BLOCK exits 1 and still emits JSON. INVALID exits 2 without a JSON payload; callers must stop on missing output or tool errors. PASS exits 0; it is evidence, not deployment authorization.

## Where did a forbidden passage appear?

Run the [optional rank example](forbidden_ranks.py) from the repository root.

```sh
python3 examples/dify-capture/forbidden_ranks.py
```

The example intentionally exits **1**. It opts in to a rule that forbids all passages from one revision, `policy@1#*`. In both synthetic captures, the current shipping policy ranks first and recall@3 stays at 1.0. In the second capture, the old returns passage appears in slot 2 of 3. The adapter returns **BLOCK**. The example keeps its entire output under `decision` and adds this separate list.

```json
{"forbidden_ranks": [{"id": "shipping", "source": "policy@1#returns", "rank": 2}]}
```

To inspect a local pair from `make_pair`, call `report(pair["before_json"], pair["after_json"], pair["k"])` from `forbidden_ranks.py` for exact IDs. Ranks start at 1. Repeated hits keep each position within the cutoff. A null occupies its own slot. With `require_known_sources=True`, the adapter reports those positions in `decision.findings[].null_positions`. An empty rank list can accompany **INVALID** or **BLOCK**, so always read the decision.

**Optional revision rule in this example only.** The installed plugin and the default `report` call treat `policy@1#*` literally. For a pair of labeled captures, set `revision_rules=True` in `report` and include the rule in the forbidden list on both sides. Use the provider’s trusted, revision-specific IDs. The first `#` separates revision from passage. The rule matches `policy@1#returns` but skips `policy@10#returns` and bare `policy@1`. Forbid the bare ID separately if needed. A URL alone cannot establish a revision.

The helper expands the fixed rule to exact IDs from both saved rankings, keeps the same labels for both runs, then calls the unchanged adapter. Recompute for each new pair. It preserves the adapter’s limits, including 100 forbidden IDs per question. Stop on exceptions, invalid data or missing output. The helper raises `ValueError` for a malformed revision rule or a conflict with a required passage. This example takes the adapter’s two JSON strings directly. The original capture mapper still requires a registry of exact IDs.

### What if a passage has an ID but no verified revision?

A [reader reproduced this case](https://github.com/langgenius/dify/discussions/49430#discussioncomment-20892673). With the approved source first, `policy#returns` in second place can still pass the rank example. It is a non-null string and the prefix `policy` does not match `policy@1`. Neither flag verifies which revision was indexed.

Check each hit against the original indexing record in the exporter and check the saved captures again before scoring. If the revision cannot be established on either side, stop. Preserve the rank for diagnosis. Using the current page revision could hide a stale copy.

**Can you trust the baseline?** A [follow-up test](https://github.com/langgenius/dify/discussions/49430#discussioncomment-20892840) moved the unknown revision to the earlier run. Even with a verified replacement, the mapper must stop before scoring. Otherwise the comparison rests on a guess about what changed.

Run these checks offline from the repository root. The first test of the rank flags illustrates the blind spot. The other four use the existing `make_pair` mapper with a frozen registry. In both runs `policy@2#main` ranks first and `faq@1#hours` ranks third at k = 3. Only the second hit changes.

```sh
(cd examples/dify-capture && python3 -m unittest -v test_forbidden_ranks.RevisionEvidenceTest)
```

| Baseline, rank 2 | Candidate, rank 2 | Expected result |
| --- | --- | --- |
| `policy#returns` | `policy@2#returns` | Stop · unverified baseline |
| `policy@2#returns` | `policy#returns` | Stop · unverified candidate |
| `policy@2#returns` | `policy@1#returns` | BLOCK · confirmed retired hit at rank 2 |
| `policy@1#returns` | `policy@2#returns` | PASS · verified replacement |

For either stop, the mapper raises `InvalidCapture` and its CLI exits 2 without a comparison. Build the registry from reviewed indexing records before either run. If all you have is the latest page hash, first connect each returned hit to the revision stored at indexing time. Capture a fresh pair if you cannot verify an old ranking. Repeat these controls after the next update.

## Try one authorized change in your own Dify app

1. Before measuring, freeze anonymous case IDs, independently reviewed required and forbidden **revision-specific source IDs**, explicit abstention flags, k, and the approved registry of revision IDs (including neutral distractors and old revisions). Keep the same query meaning, labels and result cutoff across both runs. Change only the intended index or document configuration; record provenance separately. Do not create expected IDs from retrieved results.
2. Dify's [Classic Knowledge Retrieval node](https://docs.dify.ai/en/cloud/use-dify/nodes/knowledge-retrieval) returns a ranked `result` array of chunks with content and metadata. Capture it at the final context boundary in your own authorized isolated workspace, after any rank/truncation steps. This guide does not claim the custom field below is a native Dify default: configure or export your own trustworthy per-passage `metadata.memora_revision_id` from independently verified index/revision provenance. If metadata is missing, unknown, or only exposes a stable URL/document ID, stop; a URL alone cannot tell two revisions apart. Never infer a revision from current document metadata detached from the retrieved passage.
3. Keep content local to your workspace; map or strip raw text before exporting, and only save anonymous case/revision IDs. The sample mapper accepts result-shaped objects but discards all non-required fields. Do not send documents, user queries, credentials or raw logs to Memora. Note that [Dify logs](https://docs.dify.ai/en/cloud/use-dify/monitor/logs) may retain workflow input/output, so use anonymous IDs and operator-approved retention/access.
4. The capture input for each run is an array of `{"id":"shipping","result":[{"metadata":{"memora_revision_id":"policy@2"}},null,{"metadata":{"memora_revision_id":"policy@1"}}]}`. Preserve original rank order, repetitions and explicit null positions; never omit an unknown passage or convert it to null. The mapper accepts explicit null only when it was actually present. The same case IDs must occur once in both captures. Use the same frozen policy JSON for both.
5. Run the command against your local before/after files. The emitted bundle contains strings `before_json` and `after_json`, plus integer `k`, exactly matching Compare Retrieval Revisions tool parameters documented in the adapter. Only these fields may be mapped into an authorized installed tool node; the `decision` is the local check. If using the tool later, wire a fail-closed branch on both `verdict == PASS` and `allow_release == true`; missing output, timeout, INVALID or BLOCK must not release. This visual workflow and Dify Cloud remain NOT_RUN. Native retrieval or embeddings may incur costs; no model is called by this mapper or the local adapter comparison.
6. Fix the candidate if needed, run the same frozen cases, record a real operator decision, and rerun on the next knowledge update. The registry and labels are operator assertions, not independently authenticated by this script. Never treat a passing comparison as proof of correct generated answers, index refresh or authorized deployment.
