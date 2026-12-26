# Would you ship your own change?

Start with a past incident and an ordinary control. Decide which tasks are critical and write the success criteria **before** seeing either score. Keep the test inputs and grading rules fixed. Save paired outcomes from your existing evaluations. This tool only compares labels. It never contacts a model or uploads the file.

## Try the synthetic example

From this folder with Python 3.10+ run

```sh
python3 compare.py example.csv
```

Full scores rise from 3 to 4 out of 6, but both refund trials fail in the candidate. The example exits **1** to request review. Lines 2 and 3 of the CSV identify the failed critical cases. Change those two candidate results to 1 in a copy and repeat. With no decline or failed critical case it exits 0.

## Substitute your reviewed labels

Keep your file outside the repository in a private folder. Copy the [template](example.csv) with exactly the same header. Use one line per pair. Each task needs the same complete set of trial keys. Pair runs on the same case and conditions. Use a stable trial identifier for repeated trials, such as the seed. Do not create pairs by sorting the outcomes.

| Column | Enter |
| --- | --- |
| `task` | A unique task alias shared across its trials |
| `trial` | A trial alias, unique within that task |
| `before` | 1 if the baseline met the rule, 0 if it failed |
| `after` | 1 if the candidate met the same rule, 0 if it failed |
| `critical` | 1 for a must-pass task, 0 otherwise, constant within the task |

Task and trial aliases use 1–64 ASCII letters, digits, underscores or hyphens. Mark at least one critical task. Avoid names, identifiers, queries, answers and credentials. Keep missing observations unresolved. Check completeness against your own inventory first. An entire task or trial omitted from both sides cannot be inferred from a CSV.

```sh
python3 compare.py /path/to/your/private.csv
```

The JSON output reports paired gains and losses, how many tasks improved or declined by number of successes, and rows of failed critical checks in the candidate. Even aggregates may be sensitive. It does not print the aliases. An unchanged count can hide swapped outcomes. A failed critical trial counts even when the baseline also failed.

| Exit | Meaning |
| ---: | --- |
| 0 | No task declined and no supplied critical candidate trial failed. Other checks can still block release. |
| 1 | At least one task declined or a critical candidate trial failed. Inspect the records and repeat under matched conditions. |
| 2 | Input was invalid or incomplete. Resolve it before drawing conclusions. |

## Make the next run useful

Record the usual release decision before checking the breakdown. Did a discrepancy change that decision? After the next real change, compare again using the same rules and add a separate case for any new failure. Keep the evidence inside your organization. You can [share an anonymous summary](https://github.com/danielfullsite/memora-checks/issues/4) after reviewing it. A result with no additional problems is useful too.

[Study 04 and the public data](https://github.com/danielfullsite/memora-checks/tree/main/lab/04-would-you-ship)
