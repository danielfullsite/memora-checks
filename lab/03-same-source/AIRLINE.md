[Memora Benchmark Lab](../) / [Study 03](./) / Airline cross-check

# One refund, three answers

Five replies to airline task 30 followed the **same reservation lookup and update results**. The recorded refund was **$414**. One reply gave that amount, two gave $61 and two gave $207. All five runs earned the benchmark's full reward.

| Agent | Trial | Refund stated | Earlier mention at message | Reward |
| --- | ---: | ---: | ---: | ---: |
| Claude 3.7 Sonnet | 3 | $414 | None | 1 |
| GPT-4.1 mini | 2 | $61 | 18 | 1 |
| GPT-4.1 mini | 3 | $207 | 18, during the update call | 1 |
| o4-mini | 1 | $61 | 8 | 1 |
| o4-mini | 2 | $207 | 10 | 1 |

The price per passenger fell from $537 to $330. The difference was $207 **per passenger**. Two passengers made the total $414. The update added −$414 to the payment history immediately before each reply. The simulated customer received an answer about the whole booking.

These five passed the screen below out of 16 task 30 runs. For example, GPT-4.1 trial 3 described $53 as paid. The screen requires explicit charge or refund wording, so that reply falls outside the count.

## What the payment record shows

[All 26 replies](airline.csv) come from 11 tasks. Eleven amounts disagreed with the record across six tasks (10, 11, 30, 31, 32 and 44). The four discrepancies with full reward all came from task 30. A matching amount checks only one part of a conversation.

| Final amount | Reward 0 | Reward 1 | Total |
| --- | ---: | ---: | ---: |
| Agrees | 8 | 7 | 15 |
| Disagrees | 7 | 4 | 11 |
| Total | 15 | 11 | 26 |

Tasks 11, 30 and 32 each had a group with identical evidence and both outcomes. **The same model did both on task 32.** In group 2, o4-mini reported $38 in trial 0 and $114 in trial 3. The record showed a $114 refund for three passengers. Both runs earned 0.

Within a task, `source_group` numbers distinct pairs of lookup and update result text in order of first appearance. The two decoded content strings must each match exactly. The four files also contain the same airline policy. Other messages can differ. These logs establish what the tools returned and leave open how the agent used the information.

## How replies qualified

The screen was developed while inspecting the original June 2025 [τ²-bench runs](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/results/final) (Sierra Research, MIT). The authors [document subsequent task changes](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/results/final/README.md). We use the archived records throughout.

| Remaining runs | Cumulative condition |
| ---: | --- |
| 800 | 4 agents × 50 airline tasks × 4 trials |
| 173 | Exactly one request to update reservation flights |
| 64 | That request was the sole call in its turn. Its linked successful result was followed immediately by the final text reply and a user stop. |
| 63 | The latest successful linked lookup of that reservation had one payment. The update preserved it and appended one entry. |
| 26 | The reply gave one whole-dollar amount with an explicit charge or refund direction. |

The [parser](airline.py) requires one dollar sign immediately followed by digits, with optional thousands separators. It looks for *charged* or *refund*, *refunded*, *refunds*, excluding texts with both directions. It skips *each*, *per person*, *per passenger*, *balance*, *total price* and *total fare*. We reviewed all 26 retained replies in context for what the amount referred to. This was a single review with the records visible. The screen misses other wording, multiple amounts and later explanations. Trials share tasks and the selected replies cannot estimate overall error rates or rank agents.

In the CSV, charges are positive and refunds negative. We recomputed every signed ledger change as passenger count × (new sum of segment fares − old sum). All 26 agree with that calculation. The script fails if either the passenger count changes or this cross-check fails. It compares the reply with what the simulator recorded, without judging whether the itinerary change itself was allowed.

## Did the amount appear earlier?

This follow-up check found an earlier mention in **11 of 11 disagreements** and **9 of 15 agreements**. Excluding the update request itself leaves **10 of 11** and **9 of 15**. GPT-4.1 mini's task 30 trial 3 is the one difference. Its earlier amount occurs only in assistant text sent alongside the update call. Such text may never have reached the customer.

`prior_mention` gives the last assistant message index strictly between the two tool results containing the same absolute dollar amount, or −1. The search includes assistant text accompanying calls, ignores call arguments, allows commas and a trailing .00, and checks whole amounts. It does not check the earlier amount's meaning, sign or provenance. Repetition alone cannot establish that a prior quote caused a wrong answer.

## Reproduce or review from scratch

From this directory, Python 3.10+ with its standard library can verify the redacted arithmetic, labels, counts and file digest offline.

```sh
python3 airline.py --check
python3 -m unittest test_airline
```

To check source selection and grouping, download the four pinned public archives once into a separate directory. Only the first command below requests network access. It downloads missing files and checks SHA-256 before saving. The second command reads local files and requires the regenerated table to match the published one after line-ending normalization.

```sh
python3 airline.py --raw ../../../tau-airline --fetch --check
python3 airline.py --raw ../../../tau-airline --check
```

For a fresh manual check, hide the amount, result and reward columns. Use the model's archive and zero-based `simulation` to locate the run. Read `messages[reply]` first and record the signed total or mark it unclear. Then open `messages[lookup]` and `messages[update]`, compare the payment histories and calculate the fare change. Use the two result strings to check group equality. Reveal the labels and reward last. Keep raw conversations local.
