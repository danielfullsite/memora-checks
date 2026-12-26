# Check retrieval on every pull request

Your build tells you when a test breaks. This tells you when a change to the chunking, the embedding model, the reranker or a document makes a question lose its source.

On every pull request, Memora Checks runs the same questions against the target branch and the proposed change. Open the **Retrieval check** run in GitHub Actions and select **Summary** to see the decision. The workflow uses read-only repository access and leaves no PR comments. It runs on GitHub Actions under your existing usage limits.

### Memora Checks · Review regressions

```text
recall@5: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE Q1: lost S1 (rank 1 -> not returned)
```

**Q1** means the first question in [retrieval_questions.json](retrieval_questions.json) at the PR revision. **S1** means the first expected source for that question. In the sample, the refund question lost `refunds.md`. Both numbers start at 1. Source numbers restart for each question.

## Set it up

1. Copy [retrieval-check.yml](retrieval-check.yml) to `.github/workflows/`.
2. Copy [retrieval_check.py](retrieval_check.py) to the root of your repository and change the import to your own search function.
3. Copy [retrieval_questions.json](retrieval_questions.json) next to it. Start with five to ten safe test questions, each mapped to a nonempty list of expected source names. Use synthetic examples in public repos.
4. Set `--k` in the workflow to the number of results that reach your model. Set the search limit in the Python file at least that high.
5. Open a pull request. The first one also compares both sides, because the workflow copies your questions to the target branch.

Keep the workflow and Python file together when upgrading. The workflow calls the script with `--aliases` to replace questions and sources with numbers before writing either run. Irrelevant hits become `other` so ranks stay intact.

## Inspect names locally

Run the script without `--aliases` in a trusted local checkout. Use the same questions and script on both versions. Save the files outside the checkout.

```sh
python -m pip install memora-checks==0.1.15
# On the target version
python retrieval_check.py ../before.jsonl
# On the proposed version
python retrieval_check.py ../after.jsonl
memora-checks ../before.jsonl ../after.jsonl --k 5
```

## Review the result

By default, the check fails if any question loses an expected source, even when another source improves. A pass means the change stayed within the configured loss budget. Questions can still miss their source on both versions. Review answer quality separately.

The `retrieval-check` artifact keeps both numbered runs and the report for 30 days. To block a merge, require the check in your branch rules. Leave `paths` off in that case because GitHub keeps a skipped required check pending.

## Put the result in your README

This badge tracks workflow status, including setup errors. Replace `OWNER/REPO` with your public repository.

```markdown
[![retrieval regressions](https://img.shields.io/github/actions/workflow/status/OWNER/REPO/retrieval-check.yml?label=retrieval%20regressions)](https://github.com/OWNER/REPO/actions/workflows/retrieval-check.yml)
```

The badge uses the public workflow status from Shields.io. If you use the [Memora release gate action](https://github.com/danielfullsite/memora-action) instead of the Python step, it prints this snippet in the job summary and can also write a badge with the regression count.

## Before you rely on it

- **Use separate indexes.** The script runs once in each copy of the code. If both copies read the same hosted index, nothing will look different. Build a small index inside `retrieval_check.py`, or give each run its own collection.
- **Keys** — Prefer a local index with no credentials. Keep secrets out of jobs that run untrusted PR code.
- **Not `requirements.txt`?** Change the install line to match your project.
- **Variable results** — Run it twice without a change first. Add `--max-lost N` if your team agrees to tolerate N regressions.
- **Privacy** — The question file itself is visible to repository readers. Aliases only affect the generated files. Keep customer data out of fixtures and review what your own search code prints or sends.

**En español** — En cada PR, el resumen de GitHub Actions indica qué preguntas perdieron una fuente. Q1 es la primera pregunta del archivo de esa versión y S1 es su primera fuente esperada. Los archivos de CI usan identificadores numéricos. Para ver los nombres, ejecuta el ejemplo localmente sin `--aliases`.
