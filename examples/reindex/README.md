# Did reindexing break a working RAG query?

Check your own ranked results locally with Python 3.10+. No install, sign-in, model key or reporting required. [Just one expected source? Use the browser check](https://memora.services/how-to-prevent-rag-regressions?utm_source=github&utm_medium=referral&utm_campaign=reindex_pilot#check).

## 1. Before changing the index

Download [check.py](check.py). Outside your repository, save one real retrieval as `run1.json`. Substitute your own aliases, expected parent document ID and the ranked IDs returned by your system. Use a consistent ID mapping across builds. The values below are illustrative.

```json
[{"case":"q1","required":["policy"],"forbidden":["old-policy"],"retrieved":["policy","faq"]}]
```

Run the following in the directory containing your script and exports. Set k to the number of results you actually send to the model.

```sh
python check.py run1.json --k 2
```

Keep your baseline and the index version privately. The script reads the supplied rows, never contacts a server and prints aggregate counts only. A failed first check is useful evidence too.

## 2. After the next real rebuild

Rerun the same queries. Save fresh ranked IDs as `run2.json`. Keep the labels and k fixed. If your policy changed which sources are correct, review your labels and start a new baseline.

```sh
python check.py run2.json --before run1.json --k 2
```

Exit 0 means all current checks pass, 1 means at least one failed, 2 means invalid input. Regressions and fixes count changes in whole-case pass status. `new_missing`, `new_stale` and `new_invalid_anchor` also reveal a newly introduced defect even when that case was already failing for another reason; their `resolved_*` counterparts show only that individual defect clearing. Lost evidence counts cases that dropped any previously retrieved required ID, even if already failing. Duplicate IDs consume ranks. Required means **all** listed IDs must appear. Forbidden means **none** may appear. These checks cannot establish answer correctness or independently prove a rebuild occurred.

Malformed JSON and duplicate object keys are rejected with exit 2, so an accidental repeated `retrieved` or label field cannot silently replace an earlier value. Error messages do not print the input.

## Three regression tests to adapt

- **Rewrite and move.** Rewrite a file with a unique new phrase and move a different file outside the indexed folder. After indexing settles, query both. Require the rewritten file on its new phrase and forbid the moved file at every rank within k. Also check the backing store because an absent search hit cannot prove deletion.
- **Citation drift.** Insert a header above an unchanged function. Resolve the returned line span against the new file and compare it to the expected function text. Set `anchors_valid` to the Boolean result in both exports. The checker consumes that assertion, it does not inspect the file. Keep the function ID stable.
- **Plausible but wrong citation.** Keep the answer text identical and swap the reviewed citation for an unrelated one. Run a separate case using cited IDs as the ranked list. A nonempty citation can fail source identity. Track retrieval and citation cases separately.

[Before](before.json) and [after](after.json) are synthetic fixtures. Run `python check.py after.json --before before.json --k 2` in this directory. Expect exit 1, three regressions and one fix. Run `python -m unittest` for the tests.

## Optional field reports

[Leave a first report or return to your earlier report](https://github.com/danielfullsite/memora-checks/issues/4). This is a **public** thread. Use your usual GitHub account and share only what you are comfortable making public. Never paste exports, document IDs, manifests, queries, private URLs or credentials.

- First report after a real run: “External developer, own authorized index, first check. Stack __. Cases __. Passing __. Blocker or next change __.”
- Later, reply from the same account after a real change: “Rechecked the same cases after __. Cases __. Regressions __. Fixes __. Decision __.”

Reports are voluntary and self-reported. We exclude demos, team accounts, automation and duplicate reports. A repeat requires a separate follow-up with a concrete change and result. You can use every feature without sharing a report.
