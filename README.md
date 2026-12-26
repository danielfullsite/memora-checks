<h1 align="center">
  <img src="docs/brand/memora.svg" width="76" height="76" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Find the questions your RAG upgrade broke.</strong><br>
  Your app looks up documents before an AI answers. Change the model, the chunking or the index, and some questions can stop finding the right one while the average looks fine. This names them.
</p>

<p align="center">
  <a href="https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html"><strong>Open the live demo: works on your phone, nothing to install</strong></a>
</p>

<p align="center">
  <a href="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://pypi.org/project/memora-checks/"><img alt="PyPI" src="https://img.shields.io/pypi/v/memora-checks?label=PyPI"></a>
  <a href="https://www.npmjs.com/package/memora-checks"><img alt="npm" src="https://img.shields.io/npm/v/memora-checks?label=npm"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-lightgrey"></a>
</p>

<p align="center">
  <a href="#ten-seconds">Ten seconds</a> ·
  <a href="#use-it-on-your-app">Your data</a> ·
  <a href="#benchmark-lab">Benchmark Lab</a> ·
  <a href="README.es.md">Español</a> · <a href="README.zh-CN.md">中文</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ja.md">日本語</a>
</p>

## Ten seconds

```sh
uvx memora-checks --demo    # Python 3.10+
npx memora-checks --demo    # Node.js 20+
```

No `uv`? Run `pip install memora-checks`, then `memora-checks --demo`.

<p align="center">
  <img src="docs/img/demo.gif" width="480" alt="Made-up example. The average stays at 0.5, but the source for the question refund window falls from first to third, outside the two results the AI reads. The demo command names that question.">
</p>

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

Two runs of a retriever, compared question by question. The average did not move. One question lost its source anyway. In CI the exit code is 1, so the pull request fails before the regression ships.

No dependencies, no account, no API key. Your questions and documents stay on your machine.

## What a real upgrade looks like

<a href="examples/lancedb-upgrade/eight-losses.md">
  <picture>
    <source media="(max-width: 600px)" srcset="examples/lancedb-upgrade/preview-mobile.svg">
    <img src="examples/lancedb-upgrade/preview.svg" width="100%" alt="LanceDB upgrade on 300 questions. Top-five hits rose from 278 to 282. Eight questions lost a source, twelve gained one and thirteen kept it at a lower rank.">
  </picture>
</a>

A [LanceDB upgrade](reports/2026-12-two-year-upgrade/) on 300 questions. Questions with their source in the first five results rose from 278 to 282. Twelve questions gained a source and [eight lost one](examples/lancedb-upgrade/eight-losses.md). One question about US presidents saw its source fall from **rank 2 to rank 8**. An app that passes five passages to the model would lose that evidence and never know.

**Would you ship it?** [Open the demo in your browser](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html), switch from 5 to 10 results and watch which sources come back. Nothing to install. Prefer a notebook? [Run it in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/compare.ipynb), no key needed.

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

<details>
<summary><strong>Replay the 300 questions locally with one Python file</strong></summary>

With Git and Python 3.10+ installed, the standalone script reads the saved files. No packages, no model, no index rebuild.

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

**Exit code 1 is expected.** Eight questions lost a source. Try `--k 10` to see which ones still miss it. Add `--report-only` to inspect without failing the build. Offline? [Download the ZIP](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/examples/lancedb-upgrade/memora-demo.zip) and open `demo.html`.

</details>

Planning an upgrade? [Star the repo](https://github.com/danielfullsite/memora-checks) so you find it again the day the average goes up.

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

## Benchmark Lab

Six studies that replay real changes to retrievers and agents, each with data, code and an offline tool. The pattern repeats: the score improves and individual tasks get worse.

| Study | The finding |
| --- | --- |
| [01 · Retrieval depth](lab/01-retrieval-depth/) | Switching MiniLM-L6 to MPNet gained 367 top-three hits and lost 318. Searching six deep recovered 170 of the losses. |
| [02 · Smoke tests](lab/02-smoke-tests/) | A random sample of 20 of the 300 LanceDB questions misses every one of the eight losses 57% of the time. |
| [03 · Same source, wrong answer](lab/03-same-source/) | Five simulated flight changes earned full credit. Four replies misstated the same $414 refund. |
| [04 · Would you ship it?](lab/04-would-you-ship/) | Two airline agents score 50% and 59%. On one two-booking task the lower scorer went 4/4 and the higher scorer 0/4. |
| [05 · Memory regression](lab/05-memory-regression/) | 36 scenarios, English and Spanish. A license that ends at 11:00 or 11:01 changes the right answer. |
| [06 · Agent handoff](lab/06-agent-handoff/) | Seven reasons to involve a human went in, seven came out, one rule changed. Can a second agent decide from a 160-character note? |

Also: [six RAG libraries two years apart](reports/2026-12-two-year-upgrade/) and [what a reranker does to 3,672 public queries](research/rank-v4/). Full index in [lab/](lab/).

## Guides and community

- **Plan a change** · [Embeddings](docs/guides/embedding-model-change.md) · [Index](docs/guides/reindex.md) · [Chunking](docs/guides/chunking-change.md) · [Reranker](docs/guides/reranker-change.md) · [Runtime](docs/guides/runtime-change.md)
- **Go deeper** · [Notebooks, pre-commit, agent skills and privacy](docs/guide.md) · [Memora AI Knowledge Challenge](docs/guide.md#memora-ai-knowledge-challenge)
- **Read in your language** · [Español (Python)](python/README.es.md) · [Español (Node.js)](javascript/README.es.md) · [Español (skills)](skills/README.es.md) · [简体中文](README.zh-CN.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

Did a check change your decision to ship? [Tell us what happened](https://github.com/danielfullsite/memora-checks/issues/new?template=tried-it.yml) or [get help with your first comparison](https://github.com/danielfullsite/memora-checks/issues/4). Share aggregate counts only. Keep private queries, documents and identifiers out of public threads.

Want to add an adapter? [Start contributing](CONTRIBUTING.md).

Apache-2.0. Memora Core and Cloud are separate, proprietary products and are not required to use Memora Checks.
