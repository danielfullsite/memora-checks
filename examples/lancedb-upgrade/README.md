# Would you ship this LanceDB upgrade?

We tested full-text search with default settings on LanceDB 0.17.0 and 0.42.1. The same 300 English SQuAD questions searched the same 2,067 paragraphs.

**[Inspect the eight losses on GitHub](eight-losses.md)** · [Interactive HTML](#explore-the-300-questions) · [Full experiment](../../reports/2026-12-two-year-upgrade/)

## Explore the 300 questions

1. [Open the demo in your browser](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html). To use it offline, [download the ZIP](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/examples/lancedb-upgrade/memora-demo.zip), unzip it and open `demo.html`. If you cloned the repo, open [demo.html](demo.html) directly.
2. Choose any cutoff from Top 1 to Top 10. Try 5, 6 and 7 to see the net change go from +4 to 0 to −1. Filter by lost sources, gains or drops in rank. Search by question or paragraph ID.
3. Select **Save full summary** to export a Markdown table for the selected cutoff. It contains aggregate counts across all 300 questions and the public example link.

All questions and ranks are in that one HTML file. No uploads, model calls or account required.

If your browser restricts local HTML, use the [expandable tables on GitHub](eight-losses.md#how-many-passages-reach-your-model). They show the same four cutoffs.

## Try the tie in Memora

At six passages, both versions find the expected source for **284 of 300 questions**. Which seven questions lost their source?

1. Download [the two comparison files](Memora-Top6.zip) and unzip them.
2. Open [Memora Checks](https://memora.services/checks?lang=en&utm_source=github#files). Select `before.json` first and `after.json` second, then choose **Compare**.
3. Look for the Harvard presidents question in the losses. Seven gains offset seven losses. Each file records the expected paragraph ID when present in the first six results and `outside_top_6` otherwise.

[Try one question from your own support queue](https://memora.services/try?lang=en&utm_source=github#own). Remove personal details, compare the reply with your approved answer and repeat after the next update.

## Run the comparison

From this directory in a clone, choose one of these commands.

```sh
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 5
uvx memora-checks@0.1.13 before.jsonl after.jsonl --k 5
npx memora-checks@0.1.13 before.jsonl after.jsonl --k 5
```

The standalone Python script works offline. The package runners may download the published CLI on first use.

Expect **exit code 1**. Eight questions lost their source from the top five, twelve gained one and thirteen kept it at a lower rank. Use `--report-only` for a non-blocking comparison. Changing the cutoff to ten changes the result from 290 hits before the upgrade to 289 after.

## What changed?

Since LanceDB 0.23.0, the text index stems words by default. For instance, “presidents” also matches “president” and “presidency”. The expected paragraph for one question moved from rank 2 to 8. Restoring the earlier settings recovered all eight lost top-five hits in this experiment. It also changed which other questions benefited. Choose the trade-off for your own application.

## Reproduce the views

[Before](before.jsonl) and [after](after.jsonl) are the first of three runs per version. Each row contains the question, one expected paragraph ID and the first ten results. Some lower ranks vary between runs. The same eight questions lose their source at five across the three runs.

Run `python rebuild.py --check` to verify the tables, preview charts and interactive data against these files. Run `python rebuild.py` to regenerate them. The comparison measures source retrieval, not answer accuracy.

Questions and paragraph names from [SQuAD 1.1](https://github.com/rajpurkar/SQuAD-explorer) by Rajpurkar et al., [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The two data files and their adapted rankings are shared under the same license.
