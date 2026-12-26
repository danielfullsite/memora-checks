# Memora Checks: find the questions your last RAG change broke

[![CI](https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml/badge.svg)](https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/memora-checks?label=PyPI)](https://pypi.org/project/memora-checks/)
[![npm](https://img.shields.io/npm/v/memora-checks?label=npm)](https://www.npmjs.com/package/memora-checks)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](python/README.md)
[![Node 20+](https://img.shields.io/badge/node-20%2B-brightgreen)](javascript/README.md)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-lightgrey)](LICENSE)

You changed the embedding model, the chunking or a document. The average score looks the same, but some questions that worked yesterday now miss their source. Memora Checks compares both runs question by question.

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

Local, open source (Apache-2.0), no account and no model key.

[简体中文](README.zh-CN.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md) · [Guía en español de las skills](skills/README.es.md)

## Try it in 30 seconds

```sh
pip install memora-checks && memora-checks --demo      # Python 3.10+
npx memora-checks --demo                                # or Node.js 20+
```

![memora-checks --demo typing the command and printing: recall@2 unchanged, 1 worse, 1 better, WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)](docs/img/demo.svg)

Both print the three lines above from two made-up questions. Then point it at your own export: [first own-project check](#your-first-own-project-check).

If it names a question you would have shipped broken, a star on this repository is how the next person finds it.

## The number: a cross-encoder kept Recall@10 identical and still moved 1,313 first hits

![Same 3,672 BEIR queries, four retrieval changes: how many first hits moved down, how many left the top 3](research/rank-v4/chart.svg)

On 3,672 queries from five BEIR corpora (SciFact, NFCorpus, ArguAna, SCIDOCS, FiQA), reranking the same BM25 top ten with a cross-encoder (ms-marco-MiniLM-L6-v2) preserves Recall@10 by construction. Per question it is a different story: the first judged hit moved **down in 495** queries and up in 818, and **214 lost their last judged hit in the top three** (405 gained one). A pipeline that passes three documents to the model would have lost its evidence on those 214 while every average said nothing changed. A bi-encoder reranker does the same (485 down, 220 out of the top three); dense and hybrid arms, which do change recall, are in the chart for comparison.

Replay it offline from the frozen rankings, standard library only:

```sh
cd research/rank-v4 && python score.py        # prints the 24 result lines; diff against results.txt
```

[Method, protocol and full re-run from the BEIR archives](research/rank-v4/README.md) · [Swapping only the embedding model: fp32 vs quint8 of the same model already changes 363 first results](research/rank-v5/README.md) · [the earlier 623-query run](research/rank-v3/README.md) · [Explore the rankings in the browser](https://memora.services/benchmarks/recall-at-k.html?method=rerank&corpus=scifact&k=3&q=scifact-1363#explore)

Caveats, so nobody over-reads it: one MiniLM cross-encoder and one bi-encoder, not an LLM reranker; one arm64 machine, so near ties can differ elsewhere while the frozen rankings replay exactly; BEIR judgments are incomplete; the top-3 cutoff is illustrative; generated-answer quality was not measured. The point is not that reranking is bad. The point is that an average cannot tell you which questions it broke, and a paired check can.

## Start here

| You want to | Go to |
| --- | --- |
| Set up the check in your own project with one command, and review the draft questions it writes | memora-checks init, for [Python](python/README.md#set-it-up-in-your-own-repository) or [TypeScript and JavaScript](javascript/README.md#set-it-up-in-your-own-project) |
| See which of your questions broke, with one Python file | [Compare two runs of your own retriever](examples/ranked/) |
| Check every pull request in your own GitHub Actions, with no saved baseline | [GitHub Actions example](examples/github-actions/) |
| Show a `retrieval regressions` badge in your README | [Badge snippet](examples/github-actions/README.md#put-the-result-in-your-readme) |
| Run it as a pytest test | [`retrieval_check` and `retrieval_compare` fixtures](python/README.md#inside-pytest) |
| Record what a LangChain chain retrieves, without changing it | [LangChain recorder](python/README.md#langchain) |
| Compare two captured Dify retrieval runs | [Dify capture guide and local demo](examples/dify-capture/) (Marketplace review pending) |
| Compare Knolo receipt integrity with paired retrieval checks | [Local Knolo receipt demo](examples/knolo-receipts/) |
| Detect retired LangChain chunks after an interrupted reindex | [Local timeout and stale revision check](examples/langchain-reindex-timeout/) |
| Fail a build when the first result gets worse | [Python and Node.js CLI](#reproduce-a-regression-in-minutes-free-local) |
| Catch an old document that comes back after reindexing | [LangChain and LlamaIndex notebooks](#test-stale-retrieval-after-reindexing-in-langchain-or-llamaindex) |
| See the same two runs side by side, or check one query, in the browser | [RAG Regression Checker](https://memora.services/rag-regression-checker#first-run) |

Add `--format csv` to a ranked comparison for one row per question: status (blank if unscored or unstable), lost and gained IDs as JSON lists, and the first relevant rank on each side (blank if missing or inconsistent across runs). Import question IDs as text in your spreadsheet.

Want to see it before you connect anything? [Run the demo](examples/ranked/#see-it-work-first), two commands and no install.

About to change something specific? Guides by symptom: [embedding model swap](docs/guides/embedding-model-change.md) · [reindex](docs/guides/reindex.md) · [chunking](docs/guides/chunking-change.md) · [adding a reranker](docs/guides/reranker-change.md).

Stuck, or it worked? [Tell us in four lines](https://github.com/danielfullsite/memora-checks/issues/new?title=I%20tried%20ranked_diff.py&body=Framework%20or%20vector%20store%3A%0ANumber%20of%20questions%3A%0ADid%20it%20name%20a%20question%20that%20broke%3F%20%28yes%20/%20no%20/%20could%20not%20run%20it%29%3A%0AWhat%20got%20in%20the%20way%2C%20or%20what%20was%20missing%3A%0A%0APlease%20leave%20out%20private%20questions%2C%20documents%20and%20source%20IDs.). Please leave out private questions and documents.

It checks which sources were retrieved, not the wording of the generated answer.

## Test stale retrieval after reindexing in LangChain or LlamaIndex

Run one synthetic failure and its fix with no model key. Then use your own retriever locally and repeat after a rebuild. Keep private data out of hosted notebooks.

- [LangChain notebook](https://github.com/danielfullsite/memora-checks/blob/main/examples/stale-rag/langchain-reindex.ipynb) · [Open in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/stale-rag/langchain-reindex.ipynb)
- [LlamaIndex notebook](https://github.com/danielfullsite/memora-checks/blob/main/examples/stale-rag/llamaindex-reindex.ipynb) · [Open in Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/stale-rag/llamaindex-reindex.ipynb)

## Why does RAG still retrieve outdated documents?

The current policy ranks first, but an obsolete revision reaches the model at rank two. Recall@2 is still 100%. [Compare your own ranked IDs locally](https://memora.services/rag-stale-documents?utm_source=github&utm_medium=referral&utm_campaign=stale_rag) · [Detector en español](https://memora.services/es/fuentes-obsoletas-rag?utm_source=github&utm_medium=referral&utm_campaign=stale_rag).

[Run the Python or Node.js example](examples/stale-rag/) with a failing and a corrected fixture. Repeat after each reindex with LangChain or LlamaIndex. The example checks the top k results separately from the SDK’s first-result comparison.

## Free Memora Skills

Two agents can cite the latest policy and still give yesterday’s answer. Try three local skills in Claude Code, Codex, Cursor or a compatible client. No Memora account or model key needed for the included examples.

- [Check](skills/memora-check/SKILL.md) finds a source regression or a missed abstention.
- [Impact](skills/memora-impact/SKILL.md) shows which agents still return an old value after a knowledge change.
- [Protect](skills/memora-protect/SKILL.md) keeps a reviewed source expectation for the next version.

[Install and try the examples](skills/README.md) · [Guía en español](skills/README.es.md) · [Use in GitHub Actions](skills/github-actions.md)

## Memora AI Knowledge Challenge

**Can your AI knowledge survive an update?**

Take the free challenge with your own RAG application, knowledge assistant, or support agent. The goal is not a higher average score: it is to verify that a previously correct retrieval still works after a knowledge change.

1. Reproduce the synthetic example below locally (no account or model API required for the file comparison).
2. Select a handful of authorized, representative questions from your application and record the expected stable document IDs or abstention.
3. Compare a reviewed baseline with a candidate after a document, policy, retriever, or index update. Keep labels and question order fixed.
4. Investigate any new misses, fix the candidate, and rerun the same cases. Repeat on your next knowledge update.
5. Optionally [share your sanitized aggregate results in the Challenge support thread](https://github.com/danielfullsite/memora-checks/issues/4): framework, number of labeled cases, baseline/candidate totals, new regressions, fixes, and whether you reran. Do not include questions, documents, credentials, user information, private repository links, or raw outputs. Feedback is voluntary and public.

A result of zero regressions is equally useful; there is no prize, leaderboard, or requirement to find a failure. This challenge is about paired retrieval checks, not evaluating generated answers, guaranteeing production reliability, or comparing different teams' accuracy. The synthetic example is reproducible, but is not an independent benchmark. The standalone SDK and CLI are Apache-2.0; proprietary Memora Core and Cloud are not included.

**Update knowledge. Detect regressions. Ship with confidence.**

## Choose your existing stack

Already have retrieval evaluations? Keep them. Memora only compares the same reviewed cases across two knowledge versions.

| Your existing stack | Start here |
| --- | --- |
| LangChain | [Independent LangChain installation](examples/README.md#install-and-reproduce) |
| LlamaIndex | [Independent LlamaIndex installation](examples/README.md#install-and-reproduce) |
| Promptfoo | [Reuse local JSONL exports](examples/README.md#promptfoo-check-a-local-jsonl-export) |
| DeepEval | [Reuse retrieved source IDs](examples/README.md#deepeval-compare-actual-retrieved-source-ids) |
| Other frameworks / raw JSON | [Own-project CLI check](#your-first-own-project-check) |

If your application already has its retriever and evaluation dependencies installed, add only the Memora Checks package for your language. The file comparison runs locally without a model API or Memora account. The examples use pinned, separately tested framework versions; verify your own version before enforcing a release gate.

## Reproduce a regression in minutes (free, local)

No Memora account, hosted backend, model API or runtime dependency is required for local checks. Choose Node.js 20+ or Python 3.10+ in a fresh project or environment.

```sh
npm install --save-dev --ignore-scripts memora-checks
```

Or, in an active Python virtual environment:

```sh
python -m pip install memora-checks
```

Pin the resolved version in your project dependencies or lockfile.

Registry pages: [npm](https://www.npmjs.com/package/memora-checks) · [PyPI](https://pypi.org/project/memora-checks/).

Save these three synthetic cases as `baseline.json`:

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v2"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":"returns-v1"}
]
```

Save the candidate as `candidate.json`:

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v1"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":null}
]
```

Run the installed CLI in the directory containing both files:

```sh
./node_modules/.bin/memora-check baseline.json candidate.json --max-regressions 0 --json
```

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --json
```

Expected result: baseline 2/3, candidate 2/3, one fix, one regression, exit code 1. Now correct the candidate's first actual ID to `returns-v2`. The same check returns 3/3, zero regressions, exit code 0. Both CLI behaviors were reproduced locally with these synthetic inputs. This is an illustrative regression test, not a production accuracy benchmark.

## Try your own application

### Your first own-project check

After reproducing the synthetic example above:

1. Choose 5–10 representative questions from your own development environment for which you have permission to run tests. Review the expected stable document ID for each question (or `null` if retrieval should abstain). This small set is a starting point, not a comprehensive benchmark.
2. Run the questions against your current, reviewed knowledge base. Export the expected and actual first document IDs in the JSON format above as `baseline.json`. Keep this baseline locally and do not overwrite it when changing the knowledge base.
3. Update a document, policy or index in a test environment. Run the same questions with the same labels and order against the proposed version. Export the new actual IDs as `candidate.json`.
4. Run one of these commands using the installed package:

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --json
```

```sh
./node_modules/.bin/memora-check baseline.json candidate.json --max-regressions 0 --json
```

Exit 0 means your configured thresholds pass; exit 1 means at least one threshold fails; exit 2 means invalid input or another local CLI error. Inspect baseline accuracy as well as regressions: no new regressions does not mean all cases are correct. Choose a minimum accuracy threshold appropriate for your reviewed test set using `--min-accuracy` (0–100).

Keep both files local. If a previously correct case fails, investigate the candidate, fix it and rerun the same comparison. If the revised knowledge intentionally changes the correct answer, review and version that label change separately; do not silently relabel the paired test to make a regression disappear.

### Make the check part of your next release

**With pre-commit.** Add this to `.pre-commit-config.yaml` and the comparison runs on every commit; it fails the commit on one regression and passes once the index is fixed (verified with pre-commit 4 and memora-checks 0.1.10):

```yaml
repos:
  - repo: https://github.com/danielfullsite/memora-checks
    rev: v0.1.10
    hooks:
      - id: memora-checks
        args: ["baseline.json", "candidate.json", "--max-regressions", "0"]
        always_run: true
```

Or, without taking this repository as a hook source, the equivalent local form:

```yaml
repos:
  - repo: local
    hooks:
      - id: memora-checks
        name: memora-checks (paired retrieval regression check)
        language: python
        additional_dependencies: ["memora-checks==0.1.10"]
        entry: memora-checks
        args: ["baseline.json", "candidate.json", "--max-regressions", "0"]
        pass_filenames: false
        always_run: true
```

On your next distinct knowledge update, repeat the comparison before releasing. Only promote a reviewed candidate to the new baseline after the release decision. Keep the reviewed label set and baseline version associated with that decision. Once the local workflow is reliable, run the same command as part of your CI tests and verify that nonzero exit codes fail the job before depending on it as a release gate. A passing retrieval check is only one condition for release; generated-answer quality and other application tests still matter.

Need help? [Request free, asynchronous integration guidance](https://github.com/danielfullsite/memora-checks/issues/4). Tell us only your framework and where you're blocked (install, export, compare, release, or CI). You can keep your project and evaluation data private. Optionally report which milestone you reached: installation, synthetic example, first own-project comparison, a second distinct knowledge update, or a verified CI check. Share aggregate counts only and omit project-identifying details if you prefer. You do not need to post anything to use the local CLI.

Do not commit actual customer data or evaluation records to this public repository. Your own retrieval callback may make external requests; the local file comparison does not require any.

- [JavaScript SDK and CLI](javascript/README.md)
- [Python SDK and CLI](python/README.md)
- [Framework examples: LangChain, LlamaIndex, Promptfoo, DeepEval](examples/README.md) — Native synthetic examples verified for all four frameworks; see pinned versions and scope in examples.
- [Vector store adapters: Qdrant, Chroma, Haystack](examples/adapters/) — one function each, offline demos.
- [`langchain-memora-checks`](integrations/langchain/) — `compare_retrievers(before, after, questions, k=5)` for any retriever or chain; `pip install langchain-memora-checks`.
- [Standalone GitHub Action](https://github.com/danielfullsite/memora-action) · [GitHub Marketplace listing](https://github.com/marketplace/actions/memora-release-gate)

**Releases:** The standalone SDKs are available on npm and PyPI. The Action is listed on GitHub Marketplace as a prerelease; the separate [Action v0.2.0 prerelease](https://github.com/danielfullsite/memora-action/releases/tag/v0.2.0) adds ranked baseline/candidate comparison. Check the Action repository for its current instructions and pin a reviewed commit. Local paired retrieval checks do not certify agent performance in production.

Memora Checks is licensed under Apache-2.0. Memora Core and Cloud are proprietary and are not part of this public distribution. The local check tests retrieved IDs and abstention, not generated-answer quality, general AI safety or policy correctness.

## Feedback

If you try this on your own application, [open an issue](https://github.com/danielfullsite/memora-checks/issues/new) with your framework, whether the first check ran, and what could be easier. Please share only sanitized aggregate results; never include questions, source documents or credentials.

## CLI privacy / Privacidad del CLI

Checks 0.1.9 and later do not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.

Checks 0.1.9 y posteriores no transmiten datos de uso ni crean un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.
