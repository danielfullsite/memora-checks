# Which sources did your Ragas run lose?

Three synthetic questions still have a relevant result in the top two. Mean ID recall stays at **0.6667**. Two questions lose a reference source. One of them swaps one expected source for another, so even its own recall stays flat.

From the repository root with Python 3.10+ run

```sh
python3 examples/ragas/compare.py examples/ragas/before.jsonl examples/ragas/after.jsonl --k 2
```

```text
3 questions | mean ID recall@2 0.6667 -> 0.6667
Questions losing a source 2 | gaining a source 2 | both 1
```

Exit **1** requests review whenever any reference source leaves the top k. Add `--locations` to find the swap on [before line 3](before.jsonl#L3) and [after line 1](after.jsonl#L1). The phone policy fell from rank 1 to 3 and the team policy took its place. A dash means the saved list lacks that ID.

Try `--k 3` for exit **0**. Both runs now include every reference. A rank change inside the cutoff alone passes this check. Invalid or incomplete input exits **2**.

## Compare your own saved runs

1. Use two single-turn [Ragas JSONL exports](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/dataset_schema.py#L288-L293) from `dataset.to_jsonl(...)` or save the same fields yourself. Keep the files outside the repository. Each UTF-8 line needs one object like this one.

   ```json
   {"user_input":"Can I return a gift?","reference_context_ids":["gift","returns"],"retrieved_context_ids":["gift","faq","returns"]}
   ```

2. Put the **baseline first**. Reversing the files reverses losses and gains. Plain exports carry no direction. If you add a `run` field to each row, the script checks for `before` or `after` respectively. Choose the number of results your app actually passes to the model.

   ```sh
   python3 examples/ragas/compare.py /private/baseline.jsonl /private/candidate.jsonl --k 5 --locations
   ```

3. Review the indicated lines locally. Default output contains counts and scores. Locations add line numbers and ranks. Keep the files and sensitive results private.

Rows pair by exact, unique `user_input` regardless of order. For repeated or sensitive prompts, give each pair a stable `case_id` instead. If both fields are present, the prompt must also match. Both runs need the same keys and unchanged, nonempty reference sets. Each ranking needs at least k IDs in best-first order. Use strings without outer spaces or integers. Within a list, repeated IDs including `7` and `"7"` together are rejected. Scores alone cannot recover source IDs.

## What the score means

For each question, divide the number of distinct reference IDs in the first k results by the number of distinct reference IDs. Average those fractions equally. A single hit can give partial credit. A question that loses and gains a source counts in both groups.

This example uses the [Ragas 0.4.4 sample fields](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/dataset_schema.py#L54-L90) and [IDBasedContextRecall formula](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/metrics/_context_recall.py#L256-L277) on the truncated lists. [Memora's comparison](../ranked/ranked_diff.py) runs locally with the standard library. No Ragas installation, model or API key is needed. The check measures source identity only. Tests use synthetic files and exercise the export format independently of Ragas.

```sh
python3 -m unittest discover -s examples/ragas -v
```
