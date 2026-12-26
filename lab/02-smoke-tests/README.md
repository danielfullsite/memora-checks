[Memora Benchmark Lab](../) / Study 02

# Will 20 questions catch a retrieval regression?

A LanceDB upgrade improved search results overall. Of 300 questions, 12 gained their expected source and **8 lost it** in the top five. Imagine your release check picks 20 questions at random. How often would it spot the problem?

- **57.19%** of samples miss all eight losses.
- **20.17%** include a loss, but gains elsewhere keep the hit rate flat or higher.
- **22.63%** show a decline in the hit rate.

Checking each question would flag **42.81%** of samples. Checking only whether the average fell would flag **22.63%**. Both checks use the same 20 questions.

[![Distribution of all 20-question samples for a LanceDB upgrade, a precision change and an embedding model swap.](outcomes.svg)](results.csv)

[**Download the calculator · EN / ES**](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/02-smoke-tests/memora-lab-02.zip) · [Inspect the eight losses](../../examples/lancedb-upgrade/eight-losses.md) · [100 comparisons](results.csv) · [Reproduce](#reproduce)

Unzip the file, then open `calculator.html`. Pick a scenario or enter your own counts. The calculator shows the chance of sampling at least one loss. It needs no account, network access or question text. Save an aggregate Markdown summary to share. The ZIP also contains the chart and the full CSV.

<details>
<summary>Resumen en español</summary>

En el ejemplo de LanceDB, **8 de 300 preguntas** perdieron su fuente entre los primeros cinco resultados. Al elegir 20 preguntas al azar, sin repetir, hay un **57.19 %** de probabilidad de dejar fuera las ocho. En otro **20.17 %** de las muestras aparece una pérdida, pero las mejoras en otras preguntas la ocultan en el promedio.

Revisar pregunta por pregunta detectaría alguna pérdida en el **42.81 %** de las muestras. Si solo se revisa si el promedio bajó, se detectaría en el **22.63 %**. En este conjunto se necesitan 93 preguntas para alcanzar el 95 % de probabilidad de incluir al menos una pérdida. Eso no garantiza encontrar las ocho.

Abre `calculator.html` y pulsa **ES**. Si desconoces cuántas pérdidas hay, introduce el mínimo que te preocuparía pasar por alto. Prueba siempre las preguntas críticas por separado. El estudio mide recuperación de fuentes en listas guardadas. No evalúa la respuesta final del agente.

</details>

## What changes the answer?

Each row uses its own fixed pool. A hit means at least one document marked relevant appeared within the cutoff. A loss is a hit before the change and a miss afterward. For LanceDB each question has one expected source. The BEIR datasets can have several.

| Change and cutoff | Losses / questions | No loss sampled | Losses offset by gains | Hit rate fell | Minimum for 95% detection |
| --- | ---: | ---: | ---: | ---: | ---: |
| LanceDB 0.17.0 → 0.42.1, top 5 | 8 / 300 | 57.19% | 20.17% | 22.63% | 93 |
| MiniLM-L6 quint8 → fp32, top 3 | 102 / 3,672 | 56.84% | 12.87% | 30.29% | 105 |
| MiniLM-L6 → MPNet, top 3 | 318 / 3,672 | 16.26% | 49.54% | 34.20% | 33 |

The three percentages divide **all possible samples of 20** into mutually exclusive outcomes. Rounding can change the displayed sum slightly. The last column varies the sample size until the chance of catching **at least one** loss reaches 95%.

For MiniLM → MPNet, even a sample of 33 finds just **2.86 of the 318 losses on average**. A smoke test can tell you to investigate. Finding every affected question requires more coverage.

## Correction, December 26, 2026

ArguAna's queries are also documents in its collection, so most of them retrieve their own text, which is never judged relevant and takes one of the places. These are the two BEIR rows after dropping it from both lists. The next saved result fills the place. LanceDB doesn't change.

| Change and cutoff | Losses / questions | No loss sampled | Losses offset by gains | Hit rate fell | Minimum for 95% detection |
| --- | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L6 quint8 → fp32, top 3 | 104 / 3,672 | 56.21% | 12.50% | 31.30% | 103 |
| MiniLM-L6 → MPNet, top 3 | 323 / 3,672 | 15.78% | 50.27% | 33.95% | 33 |

For MPNet, a sample of 33 finds 2.90 of the 323 losses on average. Sampling only previous hits takes 50 of 1,799 questions for fp32 and 16 of 1,799 for MPNet. The conclusion doesn't change. The rest of this page, the chart, the CSV and the calculator keep the published counts. [How it was found](../../research/rank-v4/README.md#correction-december-26-2026)

## How to use this before a release

1. **Always run the questions you cannot afford to miss.** For example, test return deadlines and warranty exceptions every time. Keep those cases separate from the random sample.
2. **Choose a failure scenario.** If the rest of your test pool has 300 questions, how many would need to break before you want a 95% chance of noticing? Enter that count as the assumed losses. If even one matters, a uniform sample needs 285 of the 300.
3. **Compare each sampled question.** Keep the cutoff equal to the number of results your application uses. Flag any lost source for review, even when the average improves. [Run a comparison on a pull request](../../examples/github-actions/).
4. **Keep a broader evaluation for improvements.** Sampling only previously successful questions makes some regressions easier to catch. It excludes every possible gain under our binary definition.

| Where we sample | LanceDB top 5 | MiniLM fp32 top 3 | MPNet top 3 |
| --- | ---: | ---: | ---: |
| All questions, minimum for 95% detection | 93 of 300 | 105 of 3,672 | 33 of 3,672 |
| Previous hits only, same target | 86 of 278 | 48 of 1,682 | 15 of 1,682 |

The loss count stays fixed when we narrow the pool to previous hits. This comparison uses only information available before the change to select eligible questions. The thresholds depend on the assumed loss count. They are not universal recommendations.

## Reproduce

Clone once with Git. Scoring uses Python 3.10+ and the standard library. No embeddings, queries to a service or API keys are needed.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks/lab/02-smoke-tests
python3 study.py --check
python3 -m unittest discover -v
```

Expect `Verified 100 comparisons and the offline calculator ZIP.` The tests also count every subset of small synthetic pools and independently verify that each published 95% threshold is minimal.

Try a hypothetical pool without any private data.

```sh
python3 study.py --pool 300 --losses 8 --sample 20
```

```text
Miss all · 57.193668%
Detect at least one · 42.806332%
Minimum for 95% detection · 93
```

Change `--losses 8` to `--losses 1`, or change `--pool 300` to `--pool 278` to sample only the original LanceDB hits. For the public artifacts, `python3 study.py --write` rebuilds the chart, CSV and offline ZIP.

## How we counted

We assume a uniform sample of distinct questions without replacement from a fixed pool. Every sampled loss is recognized by the paired check. With `Q` questions, `L` losses and sample size `s`, the chance of missing all losses is `C(Q − L, s) / C(Q, s)`. Here `C` counts combinations. The 95% boundary uses exact integer ratios.

With `G` gains, a sample containing `i` losses and `j` gains has `C(L, i) × C(G, j) × C(Q − L − G, s − i − j)` possible subsets. A loss is masked by the average when `i ≥ 1` and `j ≥ i`. We sum those counts and divide by `C(Q, s)`. The remaining samples with more losses than gains have a lower hit rate. [Source](study.py) · [Exhaustive checks](test_study.py)

**Reading the CSV.** The 100 rows reuse the same questions across settings. Four rows come from LanceDB at cutoffs 1, 3, 5 and 10. The other 96 combine four embedding changes, four depths, and five datasets plus their pooled total. These are overlapping comparisons. Do not add their sample sizes. `miss20_pct`, `masked20_pct` and `decline20_pct` describe the full pool. `all_` and `prior_` refer to all questions and previous hits only. `detect20_pct` means the chance of at least one loss in a sample of 20. `min95` is the smallest qualifying sample. Percentages are rounded for display.

**Limits.** These are exact calculations conditional on observed labels and sampling assumptions. They cannot predict the next change’s loss count. Manually selected questions, duplicate draws, different traffic weights, and repeated checks of the same fixed sample have different properties. Relevance labels can be incomplete. This study evaluates retrieval, without measuring generated answers, latency or business harm.

## Data and credit

This is a reanalysis of [public rankings at `25c5b78`](https://github.com/danielfullsite/memora-checks/tree/25c5b788c3a64a878fa5b25d94c9f4be5dfa43a5). We verify [two LanceDB input hashes](inputs.sha256) and reuse [Study 01’s scorer and 15 input hashes](../01-retrieval-depth/). The calculation starts from paired rankings for both comparisons.

- [LanceDB experiment](../../examples/lancedb-upgrade/) · [SQuAD 1.1](https://github.com/rajpurkar/SQuAD-explorer) by Rajpurkar et al. Adapted questions and rankings are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- [BEIR](https://github.com/beir-cellar/beir) by Thakur et al. and the [original dataset creators](../01-retrieval-depth/#credit). Original dataset terms apply.

[Share a replication](https://github.com/danielfullsite/memora-checks/issues/4) with the study number, pool size, cutoff, assumed losses and what changed in your release process. Review counts before posting. Keep private questions, documents, customer names and identifiers out of the thread.
