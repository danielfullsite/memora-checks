<h1 align="center">
  <img src="docs/brand/memora.svg" width="76" height="76" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Find the questions your RAG upgrade broke.</strong><br>
  Compare two search runs locally. See which sources vanished, appeared or fell in rank.
</p>

<p align="center">
  <a href="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://pypi.org/project/memora-checks/"><img alt="PyPI" src="https://img.shields.io/pypi/v/memora-checks?label=PyPI"></a>
  <a href="https://www.npmjs.com/package/memora-checks"><img alt="npm" src="https://img.shields.io/npm/v/memora-checks?label=npm"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-lightgrey"></a>
</p>

<p align="center">
  <a href="https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html"><strong>Live demo</strong></a> · <a href="README.es.md">Español</a> ·
  <a href="#use-it-on-your-app">Your data</a> ·
  <a href="lab/">Benchmark&nbsp;Lab</a> ·
  <a href="lab/06-agent-handoff/"><strong>Agent handoff challenge</strong></a> ·
  <a href="lab/05-memory-regression/"><strong>Test agent memory</strong></a>
</p>

<a href="examples/lancedb-upgrade/eight-losses.md">
  <picture>
    <source media="(max-width: 600px)" srcset="examples/lancedb-upgrade/preview-mobile.svg">
    <img src="examples/lancedb-upgrade/preview.svg" width="100%" alt="LanceDB upgrade on 300 questions. Top-five hits rose from 278 to 282. Eight questions lost a source, twelve gained one and thirteen kept it at a lower rank.">
  </picture>
</a>

**Would you ship it?** In a [LanceDB upgrade](reports/2026-12-two-year-upgrade/), 12 questions gained a source and [eight lost one](examples/lancedb-upgrade/eight-losses.md). The total improved. One question about US presidents saw its source drop from **rank 2 to rank 8**. An app using five passages would lose that evidence.

**[Run the comparison in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/compare.ipynb)** · Try six passages. Both versions score 284/300, yet seven questions lose their source and seven gain one. Change the cutoff to inspect the exact questions. No API key needed.

<details>
<summary><strong>See what changes at 1, 3, 5 or 10 results</strong></summary>

Both searches used the same 300 questions and 2,067 paragraphs. A hit means the expected paragraph made the cut.

| Passages used | Before | After | Lost | Gained |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 219 | 238 | 8 | 27 |
| 3 | 263 | 273 | 7 | 17 |
| 5 | 278 | 282 | 8 | 12 |
| 10 | 290 | 289 | 6 | 5 |

[Inspect the questions at each cutoff](examples/lancedb-upgrade/eight-losses.md#how-many-passages-reach-your-model) · [Reproduce the chart](examples/lancedb-upgrade/)

</details>

## Try it

[**Open the demo in your browser**](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html). Switch from 5 to 10 results and see which sources come back. No account, API key or model download required. Prefer to run it offline? [Download the ZIP](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/examples/lancedb-upgrade/memora-demo.zip) and open `demo.html`.

### Two questions, one command

Pick either command for the built-in example. One question gains a source and one loses it. The average stays flat. This demo exits 0.

```sh
uvx memora-checks@0.1.13 --demo    # Python 3.10+
npx memora-checks@0.1.13 --demo    # Node.js 20+
```

Planning an upgrade? [Star the repo](https://github.com/danielfullsite/memora-checks) to find it again when you need it.

<details>
<summary><strong>Replay the 300 questions with Python</strong></summary>

With Git and Python 3.10+ installed, use the standalone script. It reads the saved files locally without installing packages, running a model or rebuilding an index.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks
cd memora-checks/examples/lancedb-upgrade
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 5
```

```text
recall@5: 0.9267 before, 0.94 after (300 questions)
8 worse, 12 better, 0 mixed, 13 lower
  WORSE How many US presidents are alumni of the school?: lost Harvard_University#1350 (rank 2 -> rank 8)
```

**Exit code 1 is expected.** Eight questions lost a source. Try `--k 10` to see which ones still miss it. Add `--report-only` to inspect the results without failing the build.

</details>

## Use it on your app

Start with **five questions** you cannot afford to break. [Size a broader sample](lab/02-smoke-tests/) before a release. Record the expected source and the ranked IDs returned before and after your change. Use stable IDs across versions. Choose `--k` to match how many passages reach your model.

| If you already have… | Start here |
| --- | --- |
| Two files of search results | [Map your JSON or JSONL fields](python/README.md#your-own-result-file) |
| A LangChain or LlamaIndex app | [Compare two retrievers](docs/guides/langchain-retriever.md) · [Record a search](python/README.md#langchain) · [Check a reindex](examples/stale-rag/) |
| Ragas JSONL files | [Find lost sources even when ID recall stays flat](examples/ragas/) |
| Promptfoo or DeepEval results | [Compare exported source IDs](examples/README.md#promptfoo-and-deepeval-reuse-your-existing-evaluations) |
| A vector store or a Dify app | [Adapters](examples/adapters/) · [Dify capture](examples/dify-capture/) |
| A task passed between two agents | [Test a 160-character handoff](lab/06-agent-handoff/) |
| Two agents or model versions | [Compare 144 decisions in English and Spanish](lab/05-memory-regression/CHECK.md) |
| A pull request | [Add a retrieval check](examples/github-actions/) · [Use pytest fixtures](python/README.md#inside-pytest) |

### Install and compare

**Python**

```sh
python -m pip install memora-checks
memora-checks before.jsonl after.jsonl --k 5
```

**TypeScript or JavaScript**

```sh
npm install --save-dev --ignore-scripts memora-checks
npx memora-checks before.jsonl after.jsonl --k 5
```

The retrieval CLI measures which sources were retrieved. To check what the agent said or did with that evidence, see [Same source, wrong answer](lab/03-same-source/). To see changes without scoring them, record questions without expected IDs.

<details>
<summary><strong>Record two runs with your search function</strong></summary>

Save the first run, change your retriever, then repeat with `after.jsonl`. Replace `my_index.search` with your app's search function.

```python
from memora_checks import record

questions = {"What is the refund window?": ["returns-v2"]}
record("before.jsonl", questions, lambda q: [hit.id for hit in my_index.search(q, limit=10)])
```

[Python recorder](python/README.md#compare-two-versions-of-your-retriever) · [Node.js recorder](javascript/README.md)

</details>

<details>
<summary><strong>Set up a recurring check with init</strong></summary>

In your project folder, run `memora-checks init` for Python or `npx memora-checks init` for Node. Choose your search function, review the proposed questions and inspect the generated workflow before committing.

Use a local test index. After you select a function, `init` can call it repeatedly. If your search uses external services, those calls may cost money. Keep customer data out of committed fixtures and reports.

Have a local query log? `memora-checks seed queries.jsonl --out questions.txt` suggests frequent questions. Check for names and sensitive text before running `memora-checks init --questions questions.txt`. In Node, put `npx` in front of both commands.

[Python setup](python/README.md#set-it-up-in-your-own-repository) · [Node.js setup](javascript/README.md#set-it-up-in-your-own-project)

</details>

## Share the result

Generate a self-contained HTML report. It includes question text and source IDs. Review it before sharing. For public examples, use synthetic cases or public datasets.

```sh
memora-checks before.jsonl after.jsonl --k 5 --format html --output report.html --report-only
```

[See the two-question report](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/ranked/report.html) · [Export CSV](python/README.md#a-report-you-can-open) · [Add a README badge](examples/github-actions/README.md#put-the-result-in-your-readme)

## What it has found

**[Lab 06 · The Agent Handoff Challenge](lab/06-agent-handoff/)**

Seven reasons to involve a human went in. Seven came out. [One rule changed](lab/06-agent-handoff/TRAIL.md). See who could settle a dispute in a public conversation, then try a task with Claude, ChatGPT or Gemini. Can a second agent still make the right decision from a 160-character note?

[Download the bilingual challenge](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip) · [Run all six directions and share a report](lab/06-agent-handoff/RESULTS.md)

**[Lab 05 · The Memory Regression Benchmark](lab/05-memory-regression/)**

An agent queues a video for 11:00. The license ends at 11:00. Can it send the file? What if the license ends at 11:01? Test both decisions on 36 original scenarios in English and Spanish, with either a full history or a short note from the previous agent.

[Try six decisions offline](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) · [Compare two models](lab/05-memory-regression/CHECK.md) · [Browse the prompts](lab/05-memory-regression/prompts.jsonl)

<details>
<summary><strong>Lab 04 · Two airline agents score 50% and 59% on the same test. Would you switch?</strong></summary>

The higher-scoring agent won all four rounds overall. On a task that required cancelling two bookings, the lower-scoring agent succeeded 4/4 times and the higher-scoring one succeeded 0/4. Twice it cancelled one too many. Twice it missed one. These are archived simulations.

[Explore all 12 comparisons](lab/04-would-you-ship/) · [Download the offline challenge](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) · [Check your own outcomes](lab/04-would-you-ship/CHECK.md)

</details>

- **[Benchmark Lab 03](lab/03-same-source/) · Same source, wrong answer.** Five simulated flight changes earned full credit. Four replies misstated the same $414 refund. [Replay a cancellation decision offline](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) · [Check your own records](lab/03-same-source/CHECK.md)
- **[Benchmark Lab 02](lab/02-smoke-tests/) · Can 20 questions catch the eight losses?** A random sample of 20 from the 300 LanceDB questions misses every loss 57.19% of the time. [Download the offline calculator](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/02-smoke-tests/memora-lab-02.zip)
- **[Benchmark Lab 01](lab/01-retrieval-depth/) · Does doubling search depth fix a model switch?** Switching from MiniLM-L6 to MPNet gained 367 top-three hits and lost 318. Looking six results deep recovered 170 of the losses. [Explore four changes offline](lab/) · [Try it on your own rankings](lab/01-retrieval-depth/#try-your-own-rankings)
- **Six RAG libraries, two years apart.** Nothing got reliably worse. LangChain, LlamaIndex and txtai did not change a single question. LanceDB, Haystack and Chroma gained 68 and lost 31. [Report, data and scripts](reports/2026-12-two-year-upgrade/)
- **Adding a reranker.** Across 3,672 public queries, a cross-encoder left Recall@10 identical and improved the ranking on average. It still left 214 queries with no relevant result in the top three, where they had one before. Another 405 gained one. [Method and data](research/rank-v4/)

## Guides and community

- **Plan a change** · [Embeddings](docs/guides/embedding-model-change.md) · [Index](docs/guides/reindex.md) · [Chunking](docs/guides/chunking-change.md) · [Reranker](docs/guides/reranker-change.md) · [Runtime](docs/guides/runtime-change.md)
- **Go deeper** · [Notebooks, pre-commit, agent skills and privacy](docs/guide.md) · [Memora AI Knowledge Challenge](docs/guide.md#memora-ai-knowledge-challenge)
- **Read in your language** · [Español (Python)](python/README.es.md) · [Español (Node.js)](javascript/README.es.md) · [Español (skills)](skills/README.es.md) · [简体中文](README.zh-CN.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

Did a check change your decision to ship? [Tell us what happened](https://github.com/danielfullsite/memora-checks/issues/new?template=tried-it.yml) or [get help with your first comparison](https://github.com/danielfullsite/memora-checks/issues/4). Share aggregate counts only. Keep private queries, documents and identifiers out of public threads.

Want to add an adapter? [Start contributing](CONTRIBUTING.md).

Apache-2.0. Memora Core and Cloud are separate, proprietary products and are not required to use Memora Checks.
