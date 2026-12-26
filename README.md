# Memora Checks

**A diff for your RAG's search results. Change the model, the chunking or the index, and see which questions broke.**

![Upgrading LanceDB raised the score from 278 to 282 of 300 questions, and 8 questions that worked before lost their source. The image lists each one with its rank before and after.](docs/img/score-up-8-broke.svg)

The score went up. You would have shipped it. Memora Checks compares two runs question by question and names the ones that lost their source.

[![CI](https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml/badge.svg)](https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/memora-checks?label=PyPI)](https://pypi.org/project/memora-checks/)
[![npm](https://img.shields.io/npm/v/memora-checks?label=npm)](https://www.npmjs.com/package/memora-checks)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-lightgrey)](LICENSE)

Runs on your machine. No account, no model key, no dependencies.

## Try it

One command, nothing to set up:

```sh
uvx memora-checks --demo     # Python 3.10+
npx memora-checks --demo     # Node.js 20+
```

Or repeat the run in the picture, with the real files:

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks
cd memora-checks/examples/lancedb-upgrade
uvx memora-checks before.jsonl after.jsonl --k 5
```

```text
recall@5: 0.9267 before, 0.94 after (300 questions)
8 worse, 12 better, 0 mixed, 13 lower
  WORSE How many US presidents are alumni of the school?: lost Harvard_University#1350 (rank 2 -> rank 8)
  WORSE Which Panthers RB scored 6 TDs in the 13 games leading up to Super Bowl 50?: lost Super_Bowl_50#10 (rank 3 -> rank 10)
  ...
```

## Use it on your app

```sh
python -m pip install memora-checks
memora-checks init
```

`init` finds your search function, writes a few draft questions for you to review, and adds a GitHub Actions check once it works in a clean copy of your project. From then on, every pull request names the questions that lost their source. It lists what it found and waits for you to choose before it runs any of your code.

TypeScript or JavaScript:

```sh
npm install --save-dev --ignore-scripts memora-checks
npx memora-checks init
```

What it writes, and what to do when it picks the wrong function: [Python](python/README.md#set-it-up-in-your-own-repository) · [TypeScript and JavaScript](javascript/README.md#set-it-up-in-your-own-project)

### Or compare two runs yourself

```python
from memora_checks import record

questions = {"What is the refund window?": ["returns-v2"]}   # question: the source it should find
record("before.jsonl", questions, lambda q: [hit.id for hit in my_index.search(q, limit=10)])
```

Make your change, save `after.jsonl` the same way, then:

```sh
memora-checks before.jsonl after.jsonl --k 5
```

Exit code 1 if any question got worse, so it can stop a release. No expected sources yet? Pass a plain list of questions and see which ones changed.

## What it has found

- **Six RAG libraries, two years apart.** Nothing got reliably worse. LangChain, LlamaIndex and txtai did not change a single question. LanceDB, Haystack and Chroma gained 68 and lost 31. [Report, data and scripts](reports/2026-12-two-year-upgrade/)
- **Adding a reranker.** Across 3,672 public queries, a cross-encoder left Recall@10 identical and improved the ranking on average. It still left 214 queries with no relevant result in the top three, where they had one before. Another 405 gained one. [Method and data](research/rank-v4/)

## What it does not do

It checks which sources were found, not the wording of the answer. It needs source IDs that stay the same when you rebuild the index. It tells you what changed, and you decide whether that matters.

Already using Ragas, DeepEval or promptfoo? Keep it. If it saves results per question, Memora Checks can [compare two of those files](python/README.md#your-own-result-file).

## More

- **About to change something?** [Embedding model](docs/guides/embedding-model-change.md) · [index](docs/guides/reindex.md) · [chunking](docs/guides/chunking-change.md) · [reranker](docs/guides/reranker-change.md)
- **Your stack:** [LangChain](python/README.md#langchain) · [LlamaIndex, Promptfoo, DeepEval](examples/README.md) · [Qdrant, Chroma, Haystack](examples/adapters/) · [Dify](examples/dify-capture/) · [GitHub Actions](examples/github-actions/)
- **Everything else:** [the long guide](docs/guide.md), with notebooks, pre-commit, agent skills and privacy
- **Other languages:** [简体中文](README.zh-CN.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md) · [Español (skills)](skills/README.es.md)

Tried it, or got stuck? [Tell us in four lines](https://github.com/danielfullsite/memora-checks/issues/new?title=I%20tried%20Memora%20Checks&body=Framework%20or%20vector%20store%3A%0ANumber%20of%20questions%3A%0ADid%20it%20name%20a%20question%20that%20broke%3F%20%28yes%20/%20no%20/%20could%20not%20run%20it%29%3A%0AWhat%20got%20in%20the%20way%3A%0A%0APlease%20leave%20out%20private%20questions%2C%20documents%20and%20source%20IDs.). Please leave out private questions and documents. Want to add an adapter? Start with [CONTRIBUTING](CONTRIBUTING.md).

If it names a question you would have shipped broken, a star helps the next person find it.

Apache-2.0. Memora Core and Cloud are separate, proprietary products and are not needed here.
