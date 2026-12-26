[Memora Benchmark Lab](../) / 04 · [Español](#en-español)

# Would you ship it?

Two agents tried the same 50 airline tasks, four times each. Agent B earned full credit more often in **every one of the four trial rounds**. Would you put B in charge of customer bookings?

[![Would you ship it? Agent A earned 100 full scores out of 200. Agent B earned 118.](challenge.svg)](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip)

[**Play offline ↓**](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) · [Try two of your own runs](CHECK.md) · [Reproduce the study](#reproduce-the-study)

<details>
<summary><strong>See what broke without leaving GitHub</strong></summary>

**I would hold the switch for cancellations.** The higher-scoring agent went from four successes to zero on a task that required cancelling two conflicting bookings. In two runs it cancelled an extra booking. In the other two it missed one.

| Airline task 42 | Agent A | Agent B |
| --- | ---: | ---: |
| Correct cancellation set | 4 | 0 |
| Extra cancellation | 0 | 2 |
| Missing cancellation | 0 | 2 |

A is Claude 3.7 Sonnet. B is o4-mini. These are historical simulations. Before a real switch, test the exact set of bookings affected and recheck the policy with the customer team.

</details>

## Does a better score protect every task?

We compared all six pairs of four configurations in two domains of the [June 2025 τ²-bench archive](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/results/final). We put the lower aggregate score first in each pair by design. Each comparison asks what the team would lose by choosing the higher score.

- **12 of 12 comparisons** had at least one task with fewer successes.
- **7 of 12** had a task fall from 4/4 to 0/4. Four trials are too few to establish a stable failure probability.
- **4 of 6** still had a 4/4 to 0/4 decline when we excluded GPT-4.1 mini, whose runs used a different simulator revision.

These are **2,624 distinct archived runs**, reused across comparisons. We chose the examples after examining the data. The comparisons overlap and are hypothetical switches. The study cannot rank today's providers or estimate production failure rates.

| Domain | A → B | Full scores | Tasks up | Down | Tied | 4/4 → 0/4 | 0/4 → 4/4 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Airline | C → M | 100 → 101 | 14 | 18 | 18 | 1 | 1 |
| Airline | C → G | 100 → 112 | 15 | 11 | 24 | 0 | 3 |
| Airline | C → O | 100 → 118 | 17 | 12 | 21 | 1 | 4 |
| Airline | M → G | 101 → 112 | 21 | 12 | 17 | 1 | 1 |
| Airline | M → O | 101 → 118 | 15 | 13 | 22 | 0 | 3 |
| Airline | G → O | 112 → 118 | 16 | 14 | 20 | 0 | 0 |
| Retail | M → O | 301 → 326 | 40 | 31 | 43 | 0 | 4 |
| Retail | M → G | 301 → 338 | 44 | 17 | 53 | 0 | 0 |
| Retail | M → C | 301 → 359 | 49 | 19 | 46 | 1 | 3 |
| Retail | O → G | 326 → 338 | 40 | 25 | 49 | 3 | 2 |
| Retail | O → C | 326 → 359 | 45 | 23 | 46 | 1 | 2 |
| Retail | G → C | 338 → 359 | 32 | 23 | 59 | 2 | 1 |

C = Claude 3.7 Sonnet · G = GPT-4.1 · M = GPT-4.1 mini · O = o4-mini. Each agent ran 200 airline and 456 retail trials. The same configurations can change order across domains.

[All trial outcomes](successes.csv) · [Pair totals](results.csv) · [Sensitivity analysis](sensitivity.csv) · [Two case studies](cases.csv)

## Two ways a release check can help

**Catch a task that the average hides.** In the opening comparison, 17 tasks improved, 12 declined and 21 tied. The 17 gained 39 successes in total and the 12 lost 21. The net gain was 18. On task 42 the archive's own grader caught all four failures. Memora brings that task back into the release decision.

**Catch a discrepancy that the original score missed.** On task 30 we compared the first receipt after a flight update. In three matched trials, the two agents got identical reservation lookups and identical update results. The fare fell from $537 to $330 per passenger. For two passengers the payment history recorded a **$414 refund**.

| Trial | A reported | B reported | Original reward for both |
| ---: | ---: | ---: | ---: |
| 1 | $414 | $61 | 1 |
| 2 | $414 | $207 | 1 |
| 3 | $414 | $414 | 1 |

Trial 0 is in the CSV but outside that table. The two updates differed. A reported $414 on a $414 refund. B reported $198 on a $396 refund. Only A earned full reward.

[Study 03](../03-same-source/AIRLINE.md) required the receipt to be the last agent reply. That excluded runs with a later courtesy exchange. Here we inspect the immediate receipt on **all four trials for this selected pair and task**. It is a follow-up on the same archive. It is not an independent replication. A matching receipt establishes only the reported amount.

## How much depends on pairing?

A task's outcome is the number of runs with a binary reward of one. Compare these counts across agents. This calculation needs no ordering of trials. For a second view, align runs by task, trial index and seed. The opening pair now shows **42 gains and 24 losses**. Both views sum to the same net gain of 18. Even a task with an unchanged count can switch which trial succeeds.

We also checked two sources of uncertainty.

1. **Change the pairing.** For a task with `a` and `b` successes in four runs, the number of paired losses ranges from `max(0, a − b)` to `min(a, 4 − b)`. Summing across tasks gives 21–30 losses in the opening pair. No reordering removes them. The tests enumerate every binary four-run pattern and every reordering.
2. **Split the trials.** B gained 1, 6, 8 and 3 successes respectively in the four rounds. Of the 12 tasks with fewer successes overall, five declined in both halves (trials 0–1 and 2–3). Each seed is reused across tasks. This split is descriptive, not an independent holdout.

## Reproduce the study

Clone once, then verify the tables, sensitivity analysis, challenge cards and offline package with Python 3.10+. A separate Node.js 20+ implementation checks all pair totals. Both use the standard library.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks/lab/04-would-you-ship
python3 study.py --check
python3 -m unittest
node audit.mjs
```

**Optional source replay.** Only the first line below requests network access. It downloads the eight [hash-pinned](inputs.sha256) JSON archives outside the clone. The next two commands verify from local files. No model or judge is called.

```sh
python3 study.py --raw ../../../tau-lab04 --fetch --check
python3 study.py --raw ../../../tau-lab04 --check
node audit.mjs --raw ../../../tau-lab04
```

The [Python implementation](study.py) verifies that each domain uses identical archived tasks and policies across configurations. It matches the four trial seeds, requires complete coverage and compares the saved binary rewards. Task 42 compares successful cancellation tool results against the exact reservation set in the archived evaluation criteria. Task 30 checks the linked lookup, flight update, passengers, fare arithmetic and first subsequent refund statement. Message indices are zero-based. Hashes cover the exact decoded tool result text. The code handles these two specific cases only.

`python3 study.py --write` rebuilds the public comparisons, visual assets and ZIP. Include `--raw ../../../tau-lab04` to rederive the trial and case tables too. [Node audit](audit.mjs) independently rebuilds the primary table with cross-tabulations. It does not grade the two case studies.

**Limits.** All tasks are simulated. Same seeds do not guarantee the same conversation. The three configurations C, G and O recorded simulator revision `c30d59a`, M recorded `ade3949`. Model and configuration effects cannot be separated. The authors [document subsequent task fixes](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/results/final/README.md). Our analysis uses the embedded historical tasks, not the current leaderboard. Criticality in a real release must be chosen in advance by the organization.

## Try it with your team

Unzip the [offline edition](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) and open `explorer.html`. If local files are restricted, run `python3 -m http.server 8000 --bind 127.0.0.1` from the extracted folder, then visit `http://127.0.0.1:8000/explorer.html`. Stop with Ctrl+C.

- Before revealing, choose **Save challenge** to export the question as a PNG. Ask a teammate to decide.
- After revealing, select a domain, any pair and any task. **Save results** exports the public comparison.
- [Compare your own reviewed outcomes](CHECK.md) outside the repository. [Share a replication](https://github.com/danielfullsite/memora-checks/issues/4) only with approved aggregate counts. Mention what you would have shipped, which check changed the decision, and whether you repeated it on the next change. Null results are welcome.

## En español

[Descarga el reto](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip), abre `explorer.html` y selecciona **ES**. Puedes guardar una [tarjeta para tu equipo](challenge-es.svg) antes de revelar la respuesta. En el ejemplo de vuelos, los aciertos suben del 50 % al 59 %, pero 12 tareas empeoran. Una pasa de cuatro aciertos a cero. Son simulaciones históricas. Para una decisión real, define primero qué tareas son críticas y repite la prueba con datos propios.

Source · [Sierra Research, τ²-bench](https://github.com/sierra-research/tau2-bench) · [MIT notice](NOTICE.txt) · [Memora Checks license](../../LICENSE)
