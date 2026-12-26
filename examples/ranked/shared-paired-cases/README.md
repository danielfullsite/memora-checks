# Four small cases to check a paired comparison

Two synthetic runs of the same four questions. Use them to check that a retrieval comparison names the right questions, not only the average.

```sh
python ../ranked_diff.py before.jsonl after.jsonl --k 3
```

| Question | What changes | Expected result at `--k 3` |
| --- | --- | --- |
| `rank-only` | `a` moves from rank 1 to rank 2 | `lower`, does not fail |
| `partial-loss` | `b` is lost, `a` stays | `worse` |
| `empty-answerable` | the only source is lost and nothing is returned | `worse` |
| `unchanged` | nothing | not listed |

Recall@3 goes from 1.0 to 0.625, and the command exits 1 because two questions lost a source. There are no questions that should return nothing, so the set says nothing about abstention.

The same cases are in [ERGON](https://github.com/engel214/ergon-context-efficiency/blob/main/benchmarks/paired-evidence-cases.json), where they were agreed in [this discussion](https://github.com/engel214/ergon-context-efficiency/pull/12). Each project keeps its own copy, code and license. The IDs are made up. These cases check the comparison, not the quality of any retriever.
