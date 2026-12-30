# Use it without installing a package

Some teams don't add packages to a CI job that holds secrets. The Python comparison is one file that uses only the standard library and makes no network calls, so you can copy it into your repository and review it like your own code.

## 1. Copy the file

```sh
mkdir -p tools
curl -fsSL https://raw.githubusercontent.com/danielfullsite/memora-checks/v0.1.20/python/memora_checks/ranked.py -o tools/memora_ranked.py
```

It needs Python 3.10 or later. The first line carries its license, Apache-2.0. Keep that line when you copy it.

## 2. Write one line per question

Your evaluation already has these IDs. Save the sources each question should find and the ones your search returned, in order:

```json
{"id": "q1", "relevant": ["policy-v2"], "retrieved": ["policy-v2", "returns"]}
```

If your file uses other names, map them with `--fields id=query_id,relevant=gold,retrieved=ids`.

## 3. Compare two runs

```sh
python tools/memora_ranked.py last-night.jsonl tonight.jsonl --k 5
```

Exit code 1 means that at least one question lost a source. In a job that should report and never fail, add `--report-only`. In GitHub Actions, `--github-summary` also writes the list to the job summary:

```yaml
- run: python tools/memora_ranked.py last-night.jsonl tonight.jsonl --k 5 --report-only --github-summary
```

If the results file is committed, compare it with an earlier commit instead of keeping two files:

```sh
python tools/memora_ranked.py --baseline-from-git HEAD~1 results.jsonl --k 5
```

## Node.js

The same comparison is one file for Node.js 20 or later, with the same ranked comparison and exit codes:

```sh
mkdir -p tools
curl -fsSL https://raw.githubusercontent.com/danielfullsite/memora-checks/main/examples/ranked/ranked_diff.mjs -o tools/memora_ranked.mjs
node tools/memora_ranked.mjs last-night.jsonl tonight.jsonl --k 5
```

Keep the `.mjs` ending, so that Node.js reads it as a module. You can also import from it, for example `import { record } from "./tools/memora_ranked.mjs"`. The file is generated: [`scripts/build-single-file.mjs`](../../scripts/build-single-file.mjs) joins the two source files of the package.

## Update it

Copy the file again from a newer [release](https://github.com/danielfullsite/memora-checks/releases) and read the diff. Nothing updates by itself. `python tools/memora_ranked.py --version` prints the copied file's version.
