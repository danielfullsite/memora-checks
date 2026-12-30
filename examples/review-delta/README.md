# Same recall, more questions to review

Three customers ask about returns, shipping and warranties. In each update
another answer's source slips from first to second. Every question still finds
its source in the top two. What would a reviewer see on the fourth update?

Run from the repository root with Python 3.10 or later. The example uses the
[Memora Checks comparator](../ranked/ranked_diff.py) and synthetic rankings.
It needs no install, account, API key or network.

```sh
python3 examples/review-delta/review_delta.py
```

```text
Run 1 | Recall@2 1.0000 | 1 new, 1 lower | PASS
  New rank drops: ["returns"]
Run 2 | Recall@2 1.0000 | 1 new, 2 lower | PASS
  New rank drops: ["shipping"]
Run 3 | Recall@2 1.0000 | 1 new, 3 lower | PASS
  New rank drops: ["warranty"]
  Lower ranks grew twice: 1 -> 2 -> 3
Run 4 | Recall@2 1.0000 | 0 new, 3 lower | PASS
```

Now add `--k 1`. All three sources fall outside the cutoff by run 3.
The fourth report names every loss again and the process exits 1.

## Try your own saved results

Save a fixed reference and successive snapshots, oldest first. Use one
JSON object per line with the same question IDs and one relevant source
per question. For example, these are the two rows for a one-question trial,
one in each file.

```sh
trial=$(mktemp -d) || exit 1
printf '%s\n' '{"id":"q1","relevant":["a"],"retrieved":["a","b"]}' > "$trial/reference.jsonl"
printf '%s\n' '{"id":"q1","relevant":["a"],"retrieved":["b","a"]}' > "$trial/update.jsonl"
python3 examples/review-delta/review_delta.py "$trial/reference.jsonl" "$trial/update.jsonl" "$trial/update.jsonl"
```

The repeated file simulates a second unchanged run. Replace it with your next
export. Keep the same cutoff and reference across the series. Use aliases
for question IDs if you plan to share output. The script prints IDs locally
and keeps no history of its own.

- **Lower** counts questions whose source is still inside the cutoff but
  ranks lower than in the fixed reference. The report names a question only
  when it enters this set since the previous snapshot. A return after a
  recovery counts again. The first snapshot starts from an empty set.
- **Growth** appears after two consecutive increases in that count.
- **BLOCK** always lists sources lost from the reference's top k by question
  ID. A gain on another question cannot cancel a loss. The latest snapshot
  sets the exit code (0 for no loss, 1 for loss, 2 for invalid input).
  A reference that already misses a source will not flag it as a new loss.

[Kamal Mosadegh](https://dev.to/kamalmosadegh/comment/42d7p) suggested showing
the new count and total beside the score and collapsing repeats. This example
applies that reporting idea to retrieval ranks. It cannot determine whether a
model used the evidence or answered correctly. It does not change the
installed CLI or the comment on your pull requests.

Run the tests with `python3 -m unittest discover -s examples/review-delta`.
