<h1 align="center">
  <img src="docs/brand/memora.svg" width="72" height="72" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Which questions did your search upgrade break?</strong>
</p>

<p align="center">
  Open source retrieval regression testing for RAG and document search. Compare two versions locally or in CI to see which questions lost their source.
</p>

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/what-the-average-hides/#bge-3"><img src="docs/what-the-average-hides/minilm-bge-top3.png" width="640" alt="We swapped MiniLM-L6 for BGE-small. Top-three hits went from 1,799 to 1,797. Across 3,672 queries, 382 lost a hit and 380 gained one."></a><br>
  <a href="https://danielfullsite.github.io/memora-checks/what-the-average-hides/#bge-3"><strong>Explore all 3,672 BEIR queries</strong></a>
</p>

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/try/#en/one"><strong>Try one question</strong></a> · <a href="https://danielfullsite.github.io/memora-checks/try/#en/resume">Reopen a saved pair</a><br>
  Compare two rankings in your browser with anonymous IDs. No install or account.
</p>

<p align="center">
  <a href="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml"><img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/danielfullsite/memora-checks/ci.yml?branch=main&label=CI"></a>
  <a href="https://pypi.org/project/memora-checks/"><img alt="PyPI version" src="https://img.shields.io/pypi/v/memora-checks?label=PyPI"></a>
  <a href="https://www.npmjs.com/package/memora-checks"><img alt="npm version" src="https://img.shields.io/npm/v/memora-checks?label=npm"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue"></a>
</p>

<p align="center">
  <a href="docs/README.md">Documentation</a> ·
  <a href="https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html">Live demo</a> ·
  <a href="examples/README.md">Examples</a> ·
  <a href="lab/README.md">Benchmarks</a>
</p>

<p align="center">
  English · <a href="README.es.md">Español</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a>
</p>

<details>
<summary>Check one change in your own app · free pilot</summary>

Have results from two versions? [Compare one question](https://danielfullsite.github.io/memora-checks/try/#en/one) with the rankings you already have. [See an example](https://danielfullsite.github.io/memora-checks/try/#en).

1. Pick one question and a verified source. Give each document the same alias in both runs.
2. Enter the rankings and set `k` to the number of results your app uses. For example, with `k = 2`, source `D2` drops out when `D2 D1 D3` becomes `D1 D3 D2`.
3. Confirm the method and choose **Compare locally**. Use **Save pair with IDs** to check the next update. Keep that file private.

Want help with two changes? [Request a free pilot](https://github.com/danielfullsite/memora-checks/issues/159) with just your workflow, reviewer role and possible start week. Leave out questions, files and IDs.

</details>

<p align="center">
  <a href="examples/lancedb-upgrade/README.md">
    <picture>
      <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/terminal-dark-narrow.svg">
      <source media="(max-width: 600px)" srcset="docs/img/terminal-light-narrow.svg">
      <source media="(prefers-color-scheme: dark)" srcset="docs/img/terminal-dark.svg">
      <img src="docs/img/terminal-light.svg" width="880" alt="Terminal output of memora-checks on 300 questions. Recall at five rises from 0.9267 to 0.94, yet 8 questions are worse. The first three are listed with the source they lost and its rank before and after. The exit code is 1.">
    </picture>
  </a>
</p>

<p align="center">
  <sub>A LanceDB upgrade, 0.17.0 to 0.42.1, on 300 public questions. The score rose and eight questions lost their source.<br>Real output with color added, long lines wrapped and the list shortened.</sub>
</p>

- **Per-question results.** Every lost or gained source, with its rank before and after.
- **Made for CI and pre-commit.** Exit code 1 when a question loses its source. [Set it up](docs/guide.md#make-the-check-part-of-your-next-release).
- **Python and Node.js.** The same comparison from either command line, or as a library.
- **Text, JSON, CSV or HTML.** The HTML report is a single file you can open and share.
- **Runs on your machine.** No dependencies, no account and no API key.

## A comment on each pull request

> ### 🔴 Memora: 2 of 10 search tests got worse
> 8 still find their source.
>
> **Do you ship to Canada?**<br>
> Before: `shipping.md` came 1st<br>
> Now: nothing is found

One comment per pull request, updated on each push, also for pull requests from forks. When nothing gets worse or better, only the green check. ([See it on a made-up shop](https://github.com/danielfullsite/memora-demo/pull/1))

**From the GitHub website, with nothing to install.** For Python projects. Add these two files, and change `my_app.search:search` to your own search function.

```yaml
# .github/workflows/retrieval-check.yml
name: Retrieval check
on: pull_request
permissions:
  contents: read
jobs:
  retrieval:
    runs-on: ubuntu-latest
    steps:
      - uses: danielfullsite/memora-checks@v0.1.20
        with:
          search: my_app.search:search
```

```yaml
# .github/workflows/memora-comment.yml
name: Memora comment
on:
  workflow_run:
    workflows: [Retrieval check]
    types: [completed]
permissions:
  actions: read
  pull-requests: write
jobs:
  comment:
    if: github.event.workflow_run.event == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: danielfullsite/memora-checks@v0.1.20
```

It drafts the questions from the headings of your documents and compares each pull request with its target branch. Drafts never block a merge. [Options, permissions and limits](docs/guides/github-action.md)

**From your computer**, if your search needs a client, a key or an index, or if you want to choose the questions first:

```sh
pip install memora-checks
memora-checks init
```

It finds your search, drafts the questions and writes the workflows. [How it works](docs/guides/pr-comment.md)

## Installation

```sh
pip install memora-checks                  # Python 3.10 or later
npm install --save-dev memora-checks       # Node.js 20 or later
```

If `pip` answers `externally-managed-environment`, create a virtual environment first: `python3 -m venv .venv && . .venv/bin/activate`.

Can't add a package to your CI? [Copy one Python file](docs/guides/copy-one-file.md) into your repository instead.

Working with a coding agent? [AGENTS.md](AGENTS.md) has the steps and what it should ask you first.

To try it on a small made-up example before you add it to a project:

```sh
uvx memora-checks --demo
npx memora-checks --demo
```

<a id="use-it-on-your-app"></a>

## Usage

**1. Record what your search returns today.** List a few questions with the source each one should find, and pass your own search function. Five questions are enough to start.

```python
# record_search.py
import sys

from memora_checks import record
from my_app import search  # your search function

questions = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}

record(sys.argv[1], questions, lambda q: [hit.id for hit in search(q)])
```

```sh
python record_search.py before.jsonl
```

**2. Make your change and record again.**

```sh
python record_search.py after.jsonl
```

**3. Compare.** Set `--k` to the number of results your model receives.

```sh
memora-checks before.jsonl after.jsonl --k 5
```

```text
recall@5: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE What is the refund window?: lost returns-v2 (rank 1 -> not returned)
```

For a report you can open in a browser, add `--format html --output report.html`. It contains your questions and source IDs, so review it before you share it.

<details>
<summary>The same steps in Node.js</summary>

```js
// record-search.mjs
import { record } from "memora-checks/ranked";
import { search } from "./my-app.js"; // your search function

const questions = {
  "What is the refund window?": ["returns-v2"],
  "Where do I download an invoice?": ["billing"],
};

await record(process.argv[2], questions, async (q) => (await search(q)).map((hit) => hit.id));
```

```sh
node record-search.mjs before.jsonl
# make your change
node record-search.mjs after.jsonl
npx memora-checks before.jsonl after.jsonl --k 5
```

</details>

Already have result files? [Map your own JSON or JSONL fields](python/README.md#your-own-result-file) instead of recording again.

```sh
memora-checks before.json after.json --k 5 \
  --fields rows=results,id=query_id,relevant=gold,retrieved=ids
```

## Continuous integration

Commit `before.jsonl` and compare it with every pull request. The job fails when a question loses its source. Use a test index that the job can build or reach.

```yaml
# .github/workflows/retrieval.yml
name: Retrieval
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt memora-checks
      - run: python record_search.py after.jsonl
      - run: memora-checks before.jsonl after.jsonl --k 5 --github-summary
```

| Exit code | Meaning |
| ---: | --- |
| 0 | No question got worse, or no more than `--max-lost` allows |
| 1 | At least one question lost its source |
| 2 | The files cannot be compared |

`memora-checks init` can write the questions, the baseline and the workflow for you, in [Python](python/README.md#set-it-up-in-your-own-repository) or [Node.js](javascript/README.md#set-it-up-in-your-own-project). To avoid keeping a baseline file, use the [workflow that runs both versions](examples/github-actions/README.md).

## Integrations

| Tool | Guide |
| --- | --- |
| LangChain | [Compare two retrievers](docs/guides/langchain-retriever.md) · [Record a chain](python/README.md#langchain) · [`langchain-memora-checks`](integrations/langchain/README.md) |
| LlamaIndex | [Check a reindex](examples/stale-rag/README.md) |
| pytest | [Two fixtures](python/README.md#inside-pytest) |
| Vector stores | [Adapters](examples/adapters/README.md) for Qdrant, Chroma and others |
| Ragas, Promptfoo, DeepEval | [Reuse your exports](docs/README.md#integrations) |
| Haystack, Dify | [Haystack pipeline](examples/haystack/README.md) · [Dify capture](examples/dify-capture/README.md) |

<a id="benchmark-lab"></a>

## Measured results

Three changes that raised the total number of hits, and what happened to individual questions. A hit means that an expected source is within the first 5 or first 3 results.

| Change | Questions | Hits | Lost | Gained |
| --- | ---: | ---: | ---: | ---: |
| [LanceDB 0.17.0 to 0.42.1](reports/2026-12-two-year-upgrade/README.md), first 5 | 300 | 278 to 282 | **8** | 12 |
| [MiniLM-L6 to MPNet embeddings](lab/01-retrieval-depth/README.md), first 3 | 3,672 | 1,799 to 1,852 | **323** | 376 |
| [Adding a cross-encoder reranker](research/rank-v4/README.md), first 3 | 3,672 | 1,500 to 1,704 | **182** | 386 |

The first row uses SQuAD questions and the other two use five BEIR datasets. Each study includes its data, code and limitations. [All studies](lab/README.md)

**Correction, December 26, 2026:** the table now excludes each ArguAna query’s own text from the results. The original counts were 318 lost hits for MPNet and 214 for the reranker. Thanks to John6666, who [found it](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Details](research/rank-v4/README.md#correction-december-26-2026)

## Limitations

- It checks which sources were retrieved, not whether the generated answer is correct.
- You decide which source each question should find. A wrong label gives a wrong result.
- Source IDs must stay the same between runs. Map them first if rebuilding the index changes them.
- A small sample can miss a regression. [See how many questions you need](lab/02-smoke-tests/README.md).

## Contributing

Bug reports, adapters and examples are welcome. Start with the [contributing guide](CONTRIBUTING.md) or a [good first issue](https://github.com/danielfullsite/memora-checks/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). For help, use [Discussions](https://github.com/danielfullsite/memora-checks/discussions). Report vulnerabilities through the [security policy](SECURITY.md).

Ran it on your own project? [Tell us what it found](https://github.com/danielfullsite/memora-checks/issues/new?template=tried-it.yml), also when it found nothing or did not run. To hear about new versions, choose **Watch → Custom → Releases** at the top of this page. Each version is in the [changelog](CHANGELOG.md), and [what comes next](CONTRIBUTING.md#what-comes-next) is in the contributing guide.

If this helped you catch a lost source, star Memora Checks to find it again.

## License

[Apache-2.0](LICENSE). Made by [Memora](https://memora.services). The separate [Memora Core reference implementation](https://github.com/danielfullsite/memora-core) is also available under Apache-2.0. Checks runs locally without a Memora Cloud account. Hosted services and private modules are outside this distribution.
