# Contributing to Memora Checks

Thank you for helping. This repository holds the Apache-2.0 SDKs and CLIs (Python and Node.js), the examples and the Claude Code plugin. Memora Core and Cloud are proprietary and live elsewhere.

## Before you start

- Look for an open issue, or open one describing the change. Small fixes can go straight to a pull request.
- Issues labeled **good first issue** are scoped so a first contribution fits in one afternoon. **help wanted** marks work we would merge but have not scheduled.
- Keep private data out of everything you post: no customer questions, documents, source IDs or credentials. Synthetic fixtures only.

## Set up

```sh
git clone https://github.com/danielfullsite/memora-checks.git
cd memora-checks
python -m pip install -e ./python        # Python 3.10+
node --version                            # Node.js 20+; no install step, no dependencies
```

## Run the tests

```sh
(cd python && python -m unittest discover -s . -p 'test_*.py')
python test_integrity.py
node --test javascript/test/*.test.mjs
cmp examples/ranked/ranked_diff.py python/memora_checks/ranked.py
```

CI runs the same four commands on Python 3.10/3.12/3.13 and Node 20/22/24. A pull request needs them green.

## What a pull request needs

- One change per pull request. Refactors, docs and fixes travel separately.
- A test for any behavior change. The Python and Node implementations must keep producing identical reports (`test_integrity.py` checks this).
- No new runtime dependencies in either package without discussion first: "zero dependencies" is part of the promise.
- `python/memora_checks/ranked.py` and `examples/ranked/ranked_diff.py` must stay byte-identical.
- Do not bump package versions or touch `release.yml`; releases are cut separately.
- Public strings stay neutral: describe what the tool does, never compare it to other products.

## Reporting a bug

Use the **Bug** issue form. Include the command you ran, the exit code, the output and a synthetic input that reproduces it.

## Releases

Maintainers tag `vX.Y.Z` (or `langchain-vX.Y.Z` for the LangChain package) and run the release workflow by hand. Contributors do not need to do anything for a release.

By contributing you agree your work is licensed under Apache-2.0, like the rest of the repository.
