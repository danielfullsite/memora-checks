# Memora Checks

Compare a candidate retrieval run to an approved baseline. Fail the build when a previously correct answer breaks, even if the overall score improves.

The Node.js 20+ ES module ships with TypeScript declarations and the `memora-check` command. It has no runtime dependencies. Checks on existing files run locally without a server, model or account.

[Source quickstart and feedback](https://github.com/danielfullsite/memora-checks#readme) · [Standalone GitHub Action](https://github.com/danielfullsite/memora-action)

## Why does RAG still retrieve outdated documents?

The current policy ranks first, but an obsolete revision reaches the model at rank two. Recall@2 is still 100%. [Compare your own ranked IDs locally](https://memora.services/rag-stale-documents?utm_source=npm&utm_medium=referral&utm_campaign=stale_rag) · [Detector en español](https://memora.services/es/fuentes-obsoletas-rag?utm_source=npm&utm_medium=referral&utm_campaign=stale_rag).

[Run the Python or Node.js example](https://github.com/danielfullsite/memora-checks/tree/main/examples/stale-rag) with a failing and a corrected fixture. Repeat after each reindex with LangChain or LlamaIndex. The example checks the top k results separately from the SDK’s first-result comparison.

## Install from npm

```sh
npm install --save-dev --ignore-scripts memora-checks@0.1.7
```

See [the npm package](https://www.npmjs.com/package/memora-checks). For source review, this repository remains available.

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

Checks 0.1.7 does not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.

Checks 0.1.7 no transmite datos de uso ni crea un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.
