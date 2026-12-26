<h1 align="center">
  <img src="docs/brand/memora.svg" width="72" height="72" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Regression testing for RAG and document search.</strong>
</p>

<p align="center">
  For developers whose app looks up documents before an AI answers. After you change the embedding model, chunking, reranker or index, Memora Checks compares both versions question by question and names the ones that lost their source.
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

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/what-the-average-hides/"><strong>See what the average hides</strong></a>: ten search changes, 3,672 public questions, each one before and after.
</p>

- **Per-question results.** Every lost or gained source, with its rank before and after.
- **Made for CI and pre-commit.** Exit code 1 when a question loses its source. [Set it up](docs/guide.md#make-the-check-part-of-your-next-release).
- **Python and Node.js.** The same comparison from either command line, or as a library.
- **Text, JSON, CSV or HTML.** The HTML report is a single file you can open and share.
- **Runs on your machine.** No dependencies, no account and no API key.

## Installation

```sh
pip install memora-checks                  # Python 3.10 or later
npm install --save-dev memora-checks       # Node.js 20 or later
```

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
| [MiniLM-L6 to MPNet embeddings](lab/01-retrieval-depth/README.md), first 3 | 3,672 | 1,682 to 1,731 | **318** | 367 |
| [Adding a cross-encoder reranker](research/rank-v4/README.md), first 3 | 3,672 | 1,388 to 1,579 | **214** | 405 |

The first row uses SQuAD questions and the other two use five BEIR datasets. Each study includes its data, code and limitations. [All studies](lab/README.md)

**Correction, December 26, 2026:** in one of the five datasets, ArguAna, most queries retrieve their own text, which takes one of the three places. Without it, the reranker loses **182** of 1,500 hits and gains 386, and the embedding change loses **323** of 1,799 and gains 376. Thanks to John6666, who [found it](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Details](research/rank-v4/README.md#correction-december-26-2026)

## Limitations

- It checks which sources were retrieved, not whether the generated answer is correct.
- You decide which source each question should find. A wrong label gives a wrong result.
- Source IDs must stay the same between runs. Map them first if rebuilding the index changes them.
- A small sample can miss a regression. [See how many questions you need](lab/02-smoke-tests/README.md).

## Documentation

- [Documentation index](docs/README.md)
- Guides by change: [embedding model](docs/guides/embedding-model-change.md), [index](docs/guides/reindex.md), [chunking](docs/guides/chunking-change.md), [reranker](docs/guides/reranker-change.md), [runtime](docs/guides/runtime-change.md)
- Reference: [Python](python/README.md), [Node.js](javascript/README.md)

## Contributing

Bug reports, adapters and examples are welcome. Start with the [contributing guide](CONTRIBUTING.md) or a [good first issue](https://github.com/danielfullsite/memora-checks/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). For help, use [Discussions](https://github.com/danielfullsite/memora-checks/discussions). Report vulnerabilities through the [security policy](SECURITY.md).

## License

[Apache-2.0](LICENSE). Memora Core and Cloud are separate, proprietary products and are not required.
