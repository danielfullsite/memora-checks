[Memora Benchmark Lab](../) / Study 01

# Can doubling search depth recover what a model switch lost?

**About half, in this experiment.** Across 3,672 queries, switching from MiniLM-L6 to MPNet raised the number with a relevant result in the top three from **1,682 to 1,731**. Behind that gain of 49, **367 queries gained a hit and 318 lost one**.

We followed those 318 queries down MPNet’s ranked lists. At six results, **170 regained a hit (53.5%)**. Of those, 156 retrieved at least one original source and 14 retrieved a different relevant source only. The other **148 still missed**.

![Of the 318 top-three losses, 170 regain a judged hit by rank 6, 260 by rank 10 and 305 by rank 20.](recovery.svg)

[**Download the offline explorer · ZIP · EN / ES**](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/01-retrieval-depth/memora-lab-01.zip) · [Results CSV](results.csv) · [Reproduce](#reproduce) · [Try your data](#try-your-own-rankings)

Unzip the download and open [`explorer.html`](explorer.html) in your browser. Switch model, dataset or depth and export a PNG or Markdown summary. The file includes all data for the charts and works offline.

<details>
<summary>Resumen en español</summary>

Al cambiar de MiniLM-L6 a MPNet, **367 consultas ganaron una fuente relevante y 318 la perdieron** entre los tres primeros resultados. La mejora neta de 49 oculta las pérdidas.

Al revisar seis resultados de MPNet, 170 de las 318 consultas recuperaron al menos un documento marcado como relevante. En 156 apareció una fuente original y en 14 solo aparecieron otras fuentes relevantes. **148 siguieron sin acierto**. Si comparamos ambos modelos con seis resultados, sobre las 3,672 consultas hay 303 pérdidas y 330 ganancias.

El estudio analiza rankings publicados. Las etiquetas de relevancia pueden estar incompletas. No medimos la calidad de las respuestas, el costo ni la latencia. Descomprime el ZIP, abre `explorer.html` en tu navegador y pulsa **ES** para cambiar el idioma. Puedes guardar una imagen o un resumen con cifras públicas. Para usar tus datos, sigue el ejemplo de dos archivos locales más abajo.

</details>

## Correction, December 26, 2026

ArguAna's queries are also documents in its collection, so most of them retrieve their own text, which is never judged relevant and takes one of the places. After dropping it from both lists, the top-three hits go from **1,799 to 1,852**, with **376 gained and 323 lost**. The conclusion doesn't change. The rest of this page keeps the published counts. [How it was found](../../research/rank-v4/README.md#correction-december-26-2026)

## Two ways to count the losses

A query has a **hit** if at least one document judged relevant appears within the cutoff. Multiple relevant documents still give the query one hit. Increasing the cutoff means inspecting more entries in the same saved list.

**1. Follow the original 318 losses.** A query enters this group if MiniLM-L6 hit in the top three and MPNet missed in the top three. Membership stays fixed. Counts are cumulative.

| MPNet cutoff | Any judged hit recovered | Includes an original hit | Still missing |
| ---: | ---: | ---: | ---: |
| 3 | 0 | 0 | 318 |
| 6 | 170 | 156 | 148 |
| 10 | 260 | 247 | 58 |
| 20 | 305 | 291 | 13 |

**2. Give both models the same cutoff.** Compare all 3,672 queries again at each depth. The baseline can also find new hits when it gets more results.

| Results per query | MiniLM-L6 hits | MPNet hits | Lost | Gained | Net |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 1,682 | 1,731 | 318 | 367 | +49 |
| 6 | 2,217 | 2,244 | 303 | 330 | +27 |
| 10 | 2,573 | 2,631 | 219 | 277 | +58 |
| 20 | 2,937 | 2,983 | 164 | 210 | +46 |

Why are there **303 losses at six** when only **148** of the original losses remain? Another 155 queries first get a baseline hit at ranks 4–6 and still have no MPNet hit at six. Those questions never entered the first group.

**Before a release**, compare both systems at the number of results your application actually uses. Review the lost queries with the people who know the answers. If the original document matters, check its ID separately. A different relevant source can satisfy the benchmark without meeting your policy.

## Does it depend on the dataset?

At six results each, FiQA alone adds 42 net hits. The other four datasets together lose 15. The overall gain of 27 depends on this mix of questions.

| Dataset | Queries | Lost at 3 | Recovered by 6 | Still missing | Net at equal depth 6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SciFact | 300 | 18 | 9 | 9 | −8 |
| NFCorpus | 323 | 15 | 10 | 5 | +1 |
| ArguAna | 1,401 | 165 | 92 | 73 | −3 |
| SCIDOCS | 1,000 | 77 | 40 | 37 | −5 |
| FiQA | 648 | 43 | 19 | 24 | +42 |

Each query has equal weight. ArguAna accounts for 165 of the 318 initial losses. These are descriptive counts on five datasets. Generalization to a particular application requires its own examples.

## Does it depend on the change?

All four comparisons use the same 3,672 queries and baseline. Each candidate defines its own group of top-three losses. A high recovery fraction alone cannot rank models.

| Candidate | Lost at 3 | Recovered by 6 | Of those, an original hit | Still missing at 20 |
| --- | ---: | ---: | ---: | ---: |
| MiniLM-L6 fp32, precision change | 102 | 94 | 94 | 0 |
| MiniLM-L12 quint8 | 313 | 197 | 188 | 10 |
| BGE-small-en-v1.5 quantized | 386 | 191 | 166 | 71 |
| MPNet-base quint8 | 318 | 170 | 156 | 13 |

## Reproduce

Git and Python 3.10+ are enough. After cloning, all scoring, verification and sharing tools run locally using the standard library.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks/lab/01-retrieval-depth
python3 run.py --check
```

Expect `Verified 96 rows from 15 pinned inputs.` and a Markdown summary with `170 of 318 (53.5%)`. The check validates the input hashes, query pairings and rankings, then regenerates the CSV, chart, explorer data and offline ZIP in memory and compares them to the published versions. It exits nonzero on drift.

```sh
python3 run.py --model mpnet --corpus fiqa --k 6
python3 run.py --model bge --k 20
python3 -m unittest discover -v
node audit.mjs
```

The optional [Node.js 20+ audit](audit.mjs) recounts every cell from the saved rankings independently of Python. To regenerate the public CSV, SVG, embedded data and ZIP deliberately, use `python3 run.py --write`. This leaves the input pins unchanged.

## Try your own rankings

From this study directory, try the [five synthetic questions](before.jsonl) and their [shuffled second run](after.jsonl) first.

```sh
python3 run.py --before before.jsonl --after after.jsonl --k 6
```

A regains its original document. B finds a different relevant document. C still misses. D loses a hit only when both systems get six results. E gains a hit. So two of three original losses recover, while the equal-depth comparison has two losses and one gain.

For your own run, save one object per query per line in two UTF-8 JSONL files outside the repository. Here is one valid row.

```json
{"id":"Q1","relevant":["policy-v2","faq-v2"],"retrieved":["x","y","z","faq-v2","p","q"]}
```

Use the same unique query IDs and the same nonempty set of relevant IDs in both files. Use stable, nonblank string IDs. Supply at least `k` distinct ranked documents per query, best first. The scorer pairs by ID, rejects duplicate or missing rows, and accepts cutoffs 3, 6, 10 and 20. If your system changes document IDs between runs, map both versions to stable IDs first.

```sh
python3 run.py --before /path/to/before.jsonl --after /path/to/after.jsonl --k 6 > /path/to/summary.md
```

The local summary includes aggregate counts and the cutoff. Your data stays out of the public explorer. Review the summary before sharing. Keep private queries, paths, client names and IDs out of public posts. If your team approves, [post aggregate results in the community thread](https://github.com/danielfullsite/memora-checks/issues/4) and add one sentence about what you decided to ship. A result with zero losses is useful too.

<details>
<summary>Try a second public example with a flat average</summary>

```sh
python3 run.py --before ../../examples/lancedb-upgrade/before.jsonl --after ../../examples/lancedb-upgrade/after.jsonl --k 6
```

The [LanceDB upgrade](../../examples/lancedb-upgrade/) has **284 of 300 hits on both sides** at six, yet seven queries lose a hit and seven gain one. Among the seven losses at three, two recover by six. This is a separate sample. It contributes no rows to the BEIR study.

</details>

## Methods and provenance

- **Inputs.** This is a new analysis of [frozen rankings at `629eb49`](https://github.com/danielfullsite/memora-checks/tree/629eb49f10b89458636d0f3cd10c639974af57cd/research). [15 SHA-256 pins](inputs.sha256) cover five label files, five baseline rankings and five candidate files. We reuse the saved top 20. No models ran for this analysis.
- **Pairing.** The unit is a dataset and query ID with at least one positive judgment. `rank-v4/<dataset>.bm25.json` supplies only `id` and `gold`. Baseline rankings come from `dense` in [rank-v4](../../research/rank-v4/). Candidates come from [rank-v5](../../research/rank-v5/). Its earlier figure of 212 MPNet losses required the same nonempty judged hit set at ten. This analysis considers every query, including changes in that set.
- **Models.** Baseline `all-MiniLM-L6-v2` ONNX quint8, candidates `all-mpnet-base-v2` quint8, `all-MiniLM-L6-v2` fp32, `all-MiniLM-L12-v2` quint8 and `bge-small-en-v1.5` quantized. The original runs used 128 tokens, cosine search, mean pooling except BGE with CLS and no query instruction. The linked protocols include model and archive hashes. Rerunning inference on other hardware can shift near ties.
- **Reading the CSV.** Each row uses one `model`, `corpus` and `k`. `n` counts all paired queries. `after = before - lost + gained`. Among the fixed `initial_lost`, `recovered + missing = initial_lost`. `same_doc` counts queries with an intersection between the original top-three positive IDs and the candidate’s top `k`. Never add the pooled `all` row to its component datasets.
- **Limits.** Relevance judgments are incomplete. An unjudged document might be useful. Absence from the first 20 says nothing about later ranks. We measured retrieval only. A longer list takes more result slots and gives no guarantee about tokens, latency, cost or answer correctness.

### Credit

When reusing this analysis, cite Memora Benchmark Lab 01, the commit you used, [BEIR](https://github.com/beir-cellar/beir) (Thakur et al.) and the original datasets. These include [SciFact](https://aclanthology.org/2020.emnlp-main.609/) (Wadden et al.), [NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) (Boteva et al.), ArguAna (Wachsmuth et al.), SCIDOCS (Cohan et al.) and FiQA (Maia et al.). Original dataset terms apply. See also the [software citation](../../CITATION.cff).
