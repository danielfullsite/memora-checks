[En español](README.es.md)

# Memora Checks: RAG regression testing for Node.js

You changed the embedding model, the chunking, the reranker or a document. The average looks the same, but some questions that worked yesterday now miss their source. Memora Checks compares both runs question by question and names the ones that broke.

Node.js 20 or newer, ES module with TypeScript declarations, no runtime dependencies, no account, no model key. Comparing saved results runs locally. Connecting your own search can call any service it uses.

## See it work

```sh
npx memora-checks@0.1.13 --demo
```

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

The demo exits **0**. One question gained its source and another lost it. The average stayed flat.

**Try the 300-question [LanceDB example](https://github.com/danielfullsite/memora-checks/tree/main/examples/lancedb-upgrade).** Run this in the folder containing its two JSONL files.

```sh
npx memora-checks@0.1.13 before.jsonl after.jsonl --k 5
```

Expect **exit code 1**. Twelve questions gained their source in the top five, eight lost it, and thirteen kept it at a lower rank. Add `--report-only` to inspect changes without failing the check.

[Full README, examples and benchmark replay](https://github.com/danielfullsite/memora-checks#readme) · [Standalone GitHub Action](https://github.com/danielfullsite/memora-action)

## Why does RAG still retrieve outdated documents?

The current policy ranks first, but an obsolete revision reaches the model at rank two. Recall@2 is still 100%. [Compare your own ranked IDs locally](https://memora.services/rag-stale-documents?utm_source=npm&utm_medium=referral&utm_campaign=stale_rag) · [Detector en español](https://memora.services/es/fuentes-obsoletas-rag?utm_source=npm&utm_medium=referral&utm_campaign=stale_rag).

[Run the Python or Node.js example](https://github.com/danielfullsite/memora-checks/tree/main/examples/stale-rag) with a failing and a corrected fixture. Repeat after each reindex with LangChain or LlamaIndex. The example checks the top k results separately from the SDK’s first-result comparison.

## Install from npm

```sh
npm install --save-dev --ignore-scripts memora-checks@0.1.13
```

[npm 0.1.13](https://www.npmjs.com/package/memora-checks/v/0.1.13) includes `init`, `run`, `seed`, ranked comparisons with text, JSON, CSV or HTML output, `--against` for several candidates, and adapters for Qdrant and Chroma results.

## Set it up in your own project

Run this from the folder where your app runs, after installing its packages. Use a local or test index. Once you select a search function, `init` can send queries to its providers and incur charges.

```sh
npx memora-checks@0.1.13 init
```

It reads your TypeScript or JavaScript without running it, lists the functions that look like your search and asks which one answers your users. Without a terminal it stops there: name it with `--search path/to/file.ts:function`. Then it calls that function, up to 70 times for the default 12 questions, and writes four files. It never replaces one that exists, and it does not touch your `package.json`:

- `retrieval-check/search.mjs`: how the check calls your search. Yours to edit.
- `retrieval-check/questions.json`: **draft** questions, from an evaluation file you already have, from the headings of your documents, or the ones you give with `--ask`. Nobody has checked them. Read each one and remove its `"draft"` line when it is right.
- `retrieval-check/baseline.jsonl`: what your search finds today.
- `.github/workflows/retrieval-check.yml`: runs `memora-checks run` on every change. It is written only after the check works in a clean copy with nothing but the files that git keeps.

From then on every pull request names the questions that lost their source. A draft is named and does not fail the check. A question you checked does. When the change is meant, save the new results with `npx memora-checks@0.1.13 run --accept`.

- **Your search lives inside a route:** there is nothing to call yet. It shows you the line. Move it to an exported function, for example `search(question)`, and run it again.
- **It picked the wrong function:** choose another from the list, or `npx memora-checks@0.1.13 init --search lib/rag.ts:findRelevantContent`
- **Your index is not in git:** `npx memora-checks@0.1.13 init --build "npm run build-index"`
- **Your search needs a key:** it reads `.env.local` and `.env`, and the workflow lists the names to add as repository secrets. It never writes the values. Each run asks every question once, so a paid model is billed for that many calls. Keys are hidden from the messages it prints, as far as it can recognise them.
- **What gets committed:** your questions and the names of your sources, which anyone can read in a public repository. If your search returns text without a source, its first words are saved too.
- **TypeScript** runs through [tsx](https://tsx.is): yours if the project has it, otherwise npm downloads it to its cache.
- **Not tried yet:** Windows and macOS. Development and tests ran on Linux.
- **It cannot load:** code that only runs on Bun or inside a Cloudflare Worker, and a database that only exists on your machine is out of reach for GitHub.

## See which questions lost their source

Use stable source IDs across runs. Save the first run as `before.jsonl` and the second as `after.jsonl`.

```js
import { record } from "memora-checks/ranked";

const questions = { "How long do refunds take?": ["returns-v2"] }; // question: expected source IDs
await record("after.jsonl", questions, async (question) => (await search(question)).map((hit) => hit.id));
```

```sh
npx memora-checks@0.1.13 before.jsonl after.jsonl --k 5
```

`--k` is how many results reach your model. The command exits 0 when no question got worse, 1 when more than `--max-lost` did (default 0), and 2 when it cannot compare. `--json` prints the full comparison. Each line of a file is `{"id", "relevant", "retrieved"}`, with an optional `group`, or `abstain: true` for a question that should return nothing. Write IDs larger than 2^53 as text.

`load`, `compare`, `compareRuns` and `text` from `memora-checks/ranked` do the same inside a test.

### Your own result file

Already saving results per question? Name your fields and skip the conversion. JSON Lines and JSON files both work, and dots reach inside.

```sh
npx memora-checks@0.1.13 before.json after.json --k 5 \
  --fields rows=results,id=query_id,relevant=gold,retrieved=hits.ids \
  --same dataset,index
```

`--same` stops with exit 2 when the two files say they used different data, index or settings. In JSON Lines, write them once in a line such as `{"event": "run", "index": "2026-12"}`.

If you only save whether each question was a hit, use `hit` and leave out `--k`: `--fields rows=per_query,id=query_id,hit=hit_at_5`.

### A search that does not always return the same

Put several runs of each version in two folders:

```sh
npx memora-checks@0.1.13 runs/before runs/after --k 5
```

A question counts as worse only when every run before had its source and no run after does. What moves between runs of the same version is listed apart.

### Report without blocking

`--report-only` always exits 0 unless the files cannot be compared. `--github-summary` also writes the ranked report to the GitHub Actions job summary. Use public-safe question labels and source IDs if other people can read the logs.

## A report you can open

`--format markdown` in the source CLI writes a pasteable comparison table to stdout (or `--output report.md`), including with `--against`. It retains the comparison exit code.

`--format html` writes one self-contained page. Try it in the folder with the two [LanceDB example files](https://github.com/danielfullsite/memora-checks/tree/main/examples/lancedb-upgrade).

```sh
npx memora-checks@0.1.13 before.jsonl after.jsonl --k 5 --format html --output report.html --report-only
```

Open `report.html` locally. Reports include questions and source IDs. Review them before sharing.

## Several candidates, one baseline

Run `npx memora-checks@0.1.13 base.jsonl --against a.jsonl b.jsonl --k 5 --labels A,B`. The table shows the losses shared by all candidates, followed by the questions each one lost.

## Questions from what people really asked

To draft questions from a local query log, run `npx memora-checks@0.1.13 seed queries.jsonl --out questions.txt`. It selects up to ten frequently asked questions, skipping those asked only once by default. It filters some personal data and keys but can miss names. Review the file before using `init --questions questions.txt` in your app.

## Try a known regression

In your project directory, create two UTF-8 CSV files. The candidate retrieves a note when it should abstain. It also fixes one previous mistake. Both versions score 2/3.

**baseline.csv**

```csv
question,expected,actual
Where do I live?,city,city
What is my rent?,,
Who is my manager?,manager,
```

**candidate.csv**

```csv
question,expected,actual
Where do I live?,city,city
What is my rent?,,city
Who is my manager?,manager,manager
```

```sh
./node_modules/.bin/memora-check baseline.csv candidate.csv --max-regressions 0 --json
```

The command exits 1 because the candidate returned the city for a rent question. For this exercise, replace **candidate.csv** with the simulated output of a corrected agent. The rent question now has an empty result and the manager answer stays correct.

```csv
question,expected,actual
Where do I live?,city,city
What is my rent?,,
Who is my manager?,manager,manager
```

Run the same command with the original baseline and policy.

```sh
./node_modules/.bin/memora-check baseline.csv candidate.csv --max-regressions 0 --json
```

The command exits 0 with 3/3 correct and zero regressions. For a real agent, fix retrieval and regenerate the candidate from the agent's actual responses. Keep the expected answers and baseline unchanged.

The CLI also accepts JSON arrays or objects containing a `cases` array, including Memora Test exports. Stored scores are ignored. Each file can contain 1 to 100,000 rows and at most 64 MiB. Its extension selects the parser.

- Every row needs a nonempty `question`, `expected` and `actual`. The last two are the expected note ID and the returned top note ID. Use JSON `null` for no note or leave the CSV cell blank. CSV also treats the word `null` as empty, regardless of case.
- IDs are nonempty text or safe integers, compared as trimmed, case-sensitive strings. For example, 7 matches "7" and differs from "07".
- Use the same questions, optional categories and expected IDs in both files, in the same order. Each question must be unique within its category. Pairing ignores outer whitespace and respects case.
- A regression is a correct-to-incorrect transition. A fix goes the other way. Changing one wrong ID to another wrong ID counts as unchanged correctness.
- `--max-regressions` defaults to 0 and accepts integers from 0 to 100000. `--min-accuracy` defaults to 0 and accepts an integer percentage from 0 to 100. Both thresholds are inclusive. The accuracy floor applies to the candidate only.

## SDK

After installing the local SDK in your application, save this example in `check.mjs` and run `node check.mjs`. Replace the map lookup with your own retriever.

```js
import { check, collect, summarize } from "memora-checks";

const baseline = [
  { question: "Where do I live?", expected: "city", actual: "city" },
  { question: "What is my rent?", expected: null, actual: null },
];
const lookup = new Map([["Where do I live?", "city"]]);
const candidate = await collect(
  baseline,
  async (question) => lookup.get(question) ?? null,
);
const result = check(baseline, candidate, {
  maxRegressions: 0,
  minAccuracy: 75,
});
console.log(summarize(result));
if (!result.passed) process.exitCode = 1;
```

### collect(rows, retrieve, options)

Accepts labels or an existing baseline. It validates the full reference set before making calls. The callback receives `(question, { category, index })` with a zero-based index. It never receives the expected ID, previous answer or extra fields. It can return a note ID, null, or a promise of either. It runs sequentially and stops on the first thrown error or invalid return value. An undefined result is an error. The returned promise resolves to a new array of case rows with normalized IDs. A remote callback may transmit questions and incur charges.

### check(baselineRows, candidateRows, options)

Accepts two raw case arrays. Options are `maxRegressions`, `minAccuracy` and `lang`. Both SDK functions accept `lang` set to `"en"` or `"es"` for validation messages. Invalid inputs throw. A threshold failure returns a normal result with `passed` set to false.

The result contains `passed`, `baseline`, `candidate`, `comparison` and both thresholds. The two reports include cases. The comparison includes `wins`, `losses`, `unchanged`, `delta`, `pValue` and the individual `changes`. Changed cases use one-based numbers. Keep the full result private.

### summarize(result)

Returns the same aggregate fields as CLI `--json`. The counts include answerable cases, correct first notes (`hits`) and correct abstentions (`rejected`). Accuracy and its signed change (`delta`) are fractions. The two-sided exact McNemar p-value is descriptive and does not affect the gate. Its statistical interpretation assumes independent pairs and may be unreliable when many questions share a profile.

### Export first results from Qdrant, Chroma, Pinecone or LlamaIndex

For Qdrant, pass one point list or response with a `points` list per query. Each point needs
an `id`. For Chroma, pass the query result with its `ids` lists in query order. Both adapters
use the first ID in each list and return `null` for an empty list. Supply one expected ID
and one original question or stable label per query.

For [Pinecone query results](https://sdk.pinecone.io/typescript/types/QueryResponse.html), pass
one response with a `matches` array, or the bare array, per query to
`pineconeToCases(responses, expected, { questions })`. Each match needs an `id`.
The first match supplies the actual ID, and an empty array records `null`.

```js
import { chromaToCases, qdrantToCases } from "memora-checks";

const questions = ["How do I return it?", "Is it free?"];
const expected = ["returns", null];
const baseline = qdrantToCases(
  [{ points: [{ id: "returns", score: 0.9 }] }, []],
  expected,
  { questions },
);
const candidate = chromaToCases({ ids: [["returns"], []] }, expected, { questions });
```

Use the same question order and stable IDs in both runs before passing these cases to `check`.

For [LlamaIndex.TS retrievers](https://developers.llamaindex.ai/typescript/framework/modules/rag/retriever/),
pass one `NodeWithScore` list per question to `llamaindexToCases(results, expected, { questions })`.
It uses the first hit's `node.id_` or falls back to `node.node_id`. An empty hit list
records `null`. The adapter also accepts plain objects with these fields.
LlamaIndex creates new random IDs each time you rebuild unless you set `id_` yourself.
Give each node an ID that stays the same in both runs, or every question will look lost.

For pgvector, pass one result row array per query to `pgvectorToCases(rows, expected, { questions })`.
Select the ID as the first column for array rows (e.g. `["returns", 0.1]`), or as the `id`
field for object rows returned by clients such as `pg` and `postgres.js`. Only the first
row supplies the actual ID; an empty row array records `null`. Use stable IDs and questions
in the same order in both runs. This adapter is on `main` and not yet in npm 0.1.13.

The Pinecone and LlamaIndex adapters are on `main` and not yet in npm 0.1.13.

## GitHub Actions

Commit your approved baseline and use your project’s test command to generate the candidate on every pull request. In a job with checkout, the SDK installed from reviewed source, and Node.js 20+ configured, add these steps. Replace `npm run collect` with your own candidate generation command.

```yaml
- run: npm ci
- run: npm run collect
- run: npx --offline memora-check baseline.json candidate.json --max-regressions 0 --min-accuracy 75 --github-summary
```

Both terminal output and the GitHub job summary contain aggregate metrics only. `--github-summary` appends Markdown to the runner's `GITHUB_STEP_SUMMARY` file on pass or failure. `--json` can be used with it.

The optional **Review counts in Memora** link in that Markdown opens an editable snapshot. The fragment after `#` contains only the total, correct counts for both runs, fixes, regressions and both thresholds. It omits questions, IDs, category names and paths. The CLI makes no network requests. Anyone with the link can see or change these numbers, so rely on the original CI result for release decisions.

| Exit | Meaning                                                                 |
| ---- | ----------------------------------------------------------------------- |
| 0    | Both thresholds met                                                     |
| 1    | One or both thresholds missed                                           |
| 2    | Invalid input, bad arguments, incompatible cases or summary write error |

Run the synthetic example in the [root quickstart](https://github.com/danielfullsite/memora-checks#readme) for a reproducible paired comparison.

## License

This standalone distribution is licensed under Apache-2.0; see LICENSE and NOTICE. Hosted Memora services and proprietary modules are not included.

## CLI privacy / Privacidad del CLI

Checks 0.1.13 does not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.

Checks 0.1.13 no transmite datos de uso ni crea un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.
