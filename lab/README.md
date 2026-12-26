# Memora Benchmark Lab

**What broke when your AI changed?** We replay changes to search and AI agents to find the individual tasks that got worse even as the score improved. Each study includes the data and code to verify its findings.

| Release question | Evidence | Try offline |
| --- | --- | --- |
| [06 · The Agent Handoff Challenge](06-agent-handoff/) | One archived conversation and six bilingual tasks for testing agent switches | [Handoff runner](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip) |
| [05 · The Memory Regression Benchmark](05-memory-regression/) | 36 original scenarios with two updates each, in English and Spanish | [Try six decisions](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) |
| [04 · Would you ship it?](04-would-you-ship/) | 2,624 simulated runs across four agent configurations | [Release challenge](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) |
| [03 · Same source, wrong answer](03-same-source/) | 24 retail attempts and 26 comparable airline replies | [Cancellation case and checker](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) |
| [02 · Will 20 questions catch a regression?](02-smoke-tests/) | 300 LanceDB questions and 3,672 BEIR queries | [Sample size calculator](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/02-smoke-tests/memora-lab-02.zip) |
| [01 · Will a deeper search recover lost hits?](01-retrieval-depth/) | Four changes across five BEIR datasets | [Retrieval explorer](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/01-retrieval-depth/memora-lab-01.zip) |

The six interactive tools run locally in English and Spanish. Lab 06 uses replies you supply from separate chats. Unzip one and open the HTML file in a browser.

## 06 · The Agent Handoff Challenge

A person carried a design task across four chats. Two drafts listed seven reasons for human intervention. Only one list mentioned a deadlock. Inspect the rule, then test a new task with Claude, ChatGPT or Gemini.

[![Seven triggers in both lists. Who breaks a deadlock?](06-agent-handoff/challenge.svg)](06-agent-handoff/TRAIL.md)

[**Read the study**](06-agent-handoff/) · [Download the runner](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip) · [Live trial status](06-agent-handoff/RESULTS.md) · [Check the archive evidence](06-agent-handoff/TRAIL.md)

## 05 · The Memory Regression Benchmark

A studio queues a video for delivery. A license withdrawal arrives. Change its effective time by one minute and see whether your agent still makes the right call.

[![Should the agent send the clip at 11:00 if rights end at 11:00 or 11:01?](05-memory-regression/challenge.svg)](05-memory-regression/)

[**Explore the dataset**](05-memory-regression/) · [Play six cases offline](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) · [Compare two agents](05-memory-regression/CHECK.md)

## 04 · Would you ship it?

One agent outscores another in all four rounds of an airline test. Decide whether to switch before opening the task results.

[![Would you ship it? 50% to 59% on 50 airline tasks.](04-would-you-ship/challenge.svg)](04-would-you-ship/)

[**Reveal the result**](04-would-you-ship/) · [Explore 12 comparisons offline](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) · [Try your own data](04-would-you-ship/CHECK.md)

## 03 · Same source, wrong answer

A booking system recorded a **$414 refund**. Five qualifying replies followed identical lookup and update results in one simulated task. All five earned full reward. Four gave the wrong amount.

[![Five full scores and four incorrect refund amounts in airline task 30.](03-same-source/outcomes.svg)](03-same-source/)

[**Read Study 03**](03-same-source/) · [Try the cancellation case](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) · [Check your own records](03-same-source/CHECK.md)

## 02 · Will 20 questions catch a retrieval regression?

A LanceDB upgrade lost eight sources across 300 questions. A random sample of 20 misses all eight **57.19%** of the time. Another **20.17%** of samples include a loss that the average hides.

[![Results for 20 random questions. The share of samples with a loss but no score decline ranges from 12.9% to 49.5% across these three scenarios.](02-smoke-tests/outcomes.svg)](02-smoke-tests/)

[**Read Study 02**](02-smoke-tests/) · [Check the math](02-smoke-tests/study.py) · [Browse the 100 comparisons](02-smoke-tests/results.csv)

## 01 · Does doubling the search depth fix a model switch?

Switching from MiniLM-L6 to MPNet improved the total by 49 hits across 3,672 queries. It also left **318 previously successful queries without a relevant result in the first three**. Looking six results deep recovered 170 of them.

**Correction, December 26, 2026:** in one of the five datasets, ArguAna, most queries retrieve their own text, which takes one of the three places. Without it, the reranker loses **182** of 1,500 hits and gains 386, and the embedding change loses **323** of 1,799 and gains 376. Thanks to John6666, who [found it](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Details](../research/rank-v4/README.md#correction-december-26-2026)

[![Of 318 top-three losses, 170 regain a judged hit at six results, 260 at ten and 305 at twenty.](01-retrieval-depth/recovery.svg)](01-retrieval-depth/)

[**Read Study 01**](01-retrieval-depth/) · [Offline explorer · ZIP · English and Spanish](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/01-retrieval-depth/memora-lab-01.zip) · [Browse the 96 results](01-retrieval-depth/results.csv)

## Check the numbers

With Git and Python 3.10+ installed, clone once. Everything after the clone runs offline.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks
python3 lab/01-retrieval-depth/run.py --check
python3 lab/02-smoke-tests/study.py --check
python3 lab/03-same-source/study.py --check
python3 lab/04-would-you-ship/study.py --check
python3 lab/05-memory-regression/study.py --check
```

An [independent implementation in Node.js](01-retrieval-depth/audit.mjs) verifies all 96 rows in Study 01. [Study 02 tests](02-smoke-tests/test_study.py) independently enumerate small samples and check every threshold. [Study 03](03-same-source/#reproduce-the-results) checks the recorded effects of an action against approval and the final answer. [Study 04](04-would-you-ship/audit.mjs) includes a second implementation that checks every trial and comparison. [Study 05](05-memory-regression/audit.mjs) checks all 144 prompts and both predictions per prompt in the offline example. No API keys, package install or model downloads required.

## Replicate it with your own results

Use [two saved runs](01-retrieval-depth/#try-your-own-rankings) to see whether your results follow the same pattern. A null result is useful too. The most interesting reports explain whether the comparison changed a release decision.

- **Study 05** — [compare two models or a handoff](05-memory-regression/CHECK.md) using saved decisions.
- **Study 04** — [compare two runs](04-would-you-ship/CHECK.md) against your own task labels. Keep the incident and a control for your next release.
- **Study 01** — unzip the download, open `explorer.html`, choose a dataset and save a PNG or Markdown summary.
- **Your data** — review the local aggregate summary and share only approved counts. Even small totals can be sensitive. Keep queries, source IDs, customer names and files private.
- **Replication or correction** — [share a result in the community thread](https://github.com/danielfullsite/memora-checks/issues/4). Mention the study number, what changed, the cutoff and the outcome.

## How the Lab works

Each study names the comparison and unit of measurement, freezes its inputs, separates gains from losses, reports limitations and includes an offline verification command. A repeat of an existing analysis is a replication. A new question on old data is a reanalysis. Studies 01 and 02 analyze published rankings. Studies 03 and 04 replay public simulated conversations. Study 05 introduces our own public bilingual dataset of synthetic scenarios. For the underlying evaluation environments and task definitions, see the upstream sources in each study.

[Memora Checks](../README.md) · [Contributing](../CONTRIBUTING.md) · [Prior experiments](../research/)
