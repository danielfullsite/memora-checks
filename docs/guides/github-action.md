# The GitHub Action

Someone changes the search, the chunking or the embedding model. One comment on the pull request names the questions that lost their source, with what the search found before and what it finds now. When nothing gets worse or better, there is no comment, only the green check. No account, no API key, and Memora receives nothing.

You can add it from the GitHub website, without installing anything on your computer. To call a Python search function, use the two workflows below. If your tests already save rankings, [start with one read-only step](#with-results-you-already-have) in any language.

## Add two files

Change `my_app.search:search` to your own search function, written as `module:function`. It has to take a question and return the results, before a model writes the answer.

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

The pull request that adds them already runs the check. The comments start with the next one, once both files are on your default branch.

There are two files so that the code of a pull request never runs with permission to write. The first one runs it and can only read. The second one writes the comment and never downloads that code, which is why it works for forks too. [More about permissions](pr-comment.md#permissions-and-forks)

## What it does

1. Installs your app twice, once from the target branch and once with the change. It reads `uv.lock`, `poetry.lock`, `requirements.txt` or `pyproject.toml`.
2. Takes the questions that a JSON test set of yours already labels, or drafts up to 12 from the headings of your Markdown documents, using the target branch.
3. Asks both versions the same questions and compares the sources they find.

While the questions are drafts, a question that breaks is told and never blocks the merge. The page of the run has the drafts, ready to copy into a `retrieval-check` folder. Once they are there, corrected and without their `draft` lines, a question that loses its source fails the check.

## When it can't find or run your search

Many apps need more than one line: a client, a key, an index. Set those up on your computer, where each try takes seconds:

```sh
pip install memora-checks
memora-checks init
```

It writes the `retrieval-check` folder and the two workflows. Commit them and you are done, with no need for this action. If you prefer the short files above, use `memora-checks init --no-comment`, replace the workflow it writes with those two, and leave `search` out: the action uses the folder.

## With results you already have

Start with one question. Which source would you want a reviewer to check before shipping? Use aliases approved for logs and artifacts. Each line in each file describes one question.

```json
{"id":"q1","relevant":["s1"],"retrieved":["s1","s2"]}
```

In an existing `pull_request` job, add this step **after both files exist** in the workspace. Keep the reviewed baseline in `before.jsonl`. Have your tests regenerate `after.jsonl` on every change with the same question IDs and labels. Set `k` to the number of results your app uses. This step reads the files without checking out or running your search. Read permission (`contents: read`) is enough.

```yaml
      - uses: danielfullsite/memora-checks@v0.1.20
        with:
          before: before.jsonl
          after: after.jsonl
          k: 5
          report-only: true
```

Open **Actions → the run → Summary**. Leave out the comment workflow for a quiet first run. GitHub still records the log and summary and the Action uploads a `memora-comment` artifact for five days. Keep sensitive results local. If you later want a PR comment, set `workflows:` in the second workflow above to the name of your job’s workflow.

### Rehearse one loss before making it a required check

From the repository root, try the [saved LanceDB rankings](../../examples/lancedb-upgrade/) offline. No keys or model calls are needed.

```sh
python3 examples/ranked/ranked_diff.py examples/lancedb-upgrade/before.jsonl examples/lancedb-upgrade/after.jsonl --k 5 --report-only
```

Eight of 300 questions lose a source and 12 gain one. For “How many US presidents are alumni of the school?” the expected passage `Harvard_University#1350` falls from rank 2 to 8. A reader who gets five results loses it. In a checkout of this repo, use those two paths in the step above to reproduce the result in the job summary.

For your own change, decide whether to ship, investigate or fix the loss. If that question must keep its source, put just its two matching rows in a separate pair of files. Keep the approved row fixed and generate the other from the new index on each PR. Remove `report-only: true` for that pair once the team agrees. Verify that a known loss fails and a restored source passes before requiring the check. Replaying two unchanged files only tests the example.

## Options

| Option | What it is for |
| --- | --- |
| `search` | Your search function, as `module:function` |
| `ask` | Questions that people ask your app, one per line, instead of the ones from your tests or your headings |
| `install` | The commands that install your app, if the ones above are not right |
| `build` | The command that builds your index, such as `python ingest.py` |
| `k` | How many results reach your model. The default is 5 |
| `before`, `after` | Your own result files |
| `tests` | Files or folders that only your tests use, one per line |
| `report-only` | `true` reports losses without failing the step. Invalid inputs can still fail it. |
| `numbers` | `true` to write Q1 and S1 in the comment instead of questions and sources |
| `lang` | `es` for a comment in Spanish. It goes in the second file |
| `working-directory` | The folder of your app, if it is not the root |

Put `tests` in both files, if you use it. To choose a Python version, add `actions/setup-python` before this step. If your job already has an `actions/checkout` step, the action uses that copy.

## Before you rely on it

- **An index outside your repository.** If both versions read the same hosted index, a change to the index will not look different. Without a `retrieval-check` folder, the check stops when it sees a key that your search uses, instead of saying that all is well.
- **Paid models.** The drafts can call your search more than 70 times on each run, or up to 500 when your tests already label 100 questions. With a committed folder it is about once per question and version.
- **What it looks at.** Which source the search finds, not whether the answer is right.
- **Privacy.** Everyone who can read the repository can read the comment and the page of the run. `numbers: true` keeps the names out of the comment and of the mail that GitHub sends about it, not out of that page.
- **Pin it.** `@v0.1.20` is a fixed version. For more certainty, use the full commit of the [release](https://github.com/danielfullsite/memora-checks/releases) instead.

## Take it out

Remove the step from your existing job or delete the two dedicated workflows, whichever you added.
