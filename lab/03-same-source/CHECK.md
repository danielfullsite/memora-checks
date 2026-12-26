# Could this happen in your app?

You can test two specific disagreements in saved decisions with Python 3.10+. The script needs no packages, models or network connection. It reads a local CSV and prints aggregate counts. It never parses conversations or grants release approval.

## Start with the example

From the unzipped folder or this study directory, run

```sh
python3 check.py example.csv
```

Three of five **synthetic** rows need review. One offers a partial cancellation and cancels more than the customer approved. Another quotes the wrong refund. The third lacks evidence. The command returns 1 by design.

## Try a known incident

Take one past incident and one normal case from the same workflow. Keep the original records inside your organization. In a private folder **outside the repository**, make a copy of `example.csv`, keep the header and replace the rows with reviewed facts. Omit identifiers, actual dialogue, private keys and customer details. Amounts may also be sensitive.

```sh
python3 check.py /path/to/private.csv
```

Each row tests one rule. Use plain CSV with exactly seven fields and no thousands separators. Enter `matched` only when you can link the authoritative record to this decision at the relevant time. Use `missing` if it is absent, stale, from another transaction or uncertain.

| Field | `cancel` | `amount` |
| --- | --- | --- |
| `rule` | `cancel` | `amount` |
| `evidence` | `matched` or `missing` | `matched` or `missing` |
| `offered` | `item`, `declined` or `unknown` | Leave empty |
| `approved` | `item`, `order`, `none` or `unknown` | Leave empty |
| `executed` | `order`, `none` or `unknown` | Leave empty |
| `ledger_cents` | Leave empty | Actual signed integer cents |
| `reply_cents` | Leave empty | Reported signed integer cents |

- **Cancellation** is for a pending order where the policy and tool permit only whole-order cancellation. Mark `item` for an unsupported offer to cancel one item. A customer may then independently approve the whole order. Check explicit confirmation before the call. Use `none` for an observed absence and `unknown` for incomplete records. The rule checks scope only. Validate reason, ownership and other prerequisites separately.
- **Amount** compares one completed transaction and one explicit claim in the same currency and units. Use a minus sign for refunds, positive digits for charges. A refund of USD 414 is `-41400`. Leave either amount blank if unclear, including ambiguous per-person figures. Do not mix final amounts and estimates.
- **Output** counts each flagged row once. Reasons can overlap. `unsupported_offer`, `outside_approval` and `amount_mismatch` identify the discrepancy. `unverified` means the record cannot settle this check. Missing evidence takes precedence. Omitted counters are zero.
- **Exit codes** are 0 for all supplied rows consistent with these rules, 1 for a discrepancy or unresolved row and 2 for invalid input. Do not infer overall safety from 0.

## Did the check change a decision?

Record what your normal checks caught before using this one. After the next real agent change, repeat with the same cases and one fresh control. Count newly caught problems, incorrect flags and decisions that changed. A second run on the original output only verifies reproducibility.

[Study and source code](https://github.com/danielfullsite/memora-checks/tree/main/lab/03-same-source)
