// node --test javascript/test/ranked.test.mjs
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { compare, load, parse, record, text } from "../src/ranked.js";
import { check } from "../src/checks.js";

const cli = fileURLToPath(new URL("../cli/check.js", import.meta.url));
const python = fileURLToPath(new URL("../../python/memora_checks/ranked.py", import.meta.url));
const pythonCommand = process.platform === "win32" ? "python" : "python3";
const dir = mkdtempSync(join(tmpdir(), "memora-ranked-"));
test.after(() => rmSync(dir, { recursive: true, force: true }));
const file = (name, rows) => {
  writeFileSync(join(dir, name), rows.map((row) => JSON.stringify(row)).join("\n"));
  return join(dir, name);
};
const normalize = (result) => ({
  ...result,
  stdout: result.stdout?.replaceAll("\r\n", "\n"),
  stderr: result.stderr?.replaceAll("\r\n", "\n"),
});
const run = (command, args) => normalize(spawnSync(command, args, { encoding: "utf8" }));

const before = [
  { id: "lost", relevant: ["a"], retrieved: ["a", "b"], group: "exact" },
  { id: "mixed", relevant: ["a", "c"], retrieved: ["a", "b"], group: "exact" },
  { id: "found", expected: [7], retrieved: ["b", "b"] },
  { id: "lower", evidence: ["a"], retrieved: ["a", "b"], kind: "typo" },
  { id: "quiet", abstain: true, retrieved: [null] },
  { id: "no labels", retrieved: ["a", "b"] },
  { id: "half labeled", retrieved: ["a"] },
  { event: "start", version: 1 },
];
const after = [
  { id: "mixed", relevant: ["c", "a"], retrieved: ["c", "b", "a"], group: "exact" },
  { id: "lost", relevant: ["a"], retrieved: ["b", null, "a"], group: "exact" },
  { id: "found", expected: ["7"], ranked: ["b", 7] },
  { id: "lower", evidence: ["a"], retrieved: ["b", "a"], kind: "typo" },
  { id: "quiet", abstain: true, retrieved: ["b"] },
  { id: "no labels", retrieved: ["a", "z"] },
  { id: "half labeled", relevant: ["a"], retrieved: ["a"] },
];

test("names each question that changed", async () => {
  const result = compare(await load(file("a.jsonl", before)), await load(file("b.jsonl", after)), 2);
  assert.equal(
    text(result),
    `recall@2: 0.7 before, 0.7 after (5 questions)
2 worse, 1 better, 1 mixed, 1 lower
  WORSE lost: lost a (rank 1 -> rank 3)
  WORSE quiet: should abstain, now returns a source
  MIXED mixed: lost a (rank 1 -> rank 3)
  LOWER lower: still found a (rank 1 -> rank 2)
1 of 1 questions without expected sources changed their first 2 results
  CHANGED no labels: gone b; new z
  group exact: 2 of 2 got worse
  group typo: 0 of 1 got worse`,
  );
});

test("prints and exits like the Python command", { skip: run("python3", ["--version"]).error && "needs python3" }, () => {
  const [a, b] = [file("a.jsonl", before), file("b.jsonl", after)];
  // 1 of 32 found: both languages must round the exact tie 0.03125 the same way.
  const tie = Array.from({ length: 32 }, (_, i) => ({ id: `q${i}`, relevant: ["a"], retrieved: i ? ["b"] : ["a"] }));
  const t = file("t.jsonl", tie);
  for (const args of [[a, b, "--k", "2"], [a, b, "--k=9"], [a, b, "--k", "2", "--max-lost", "3"], [t, t, "--k", "1"], [a, t, "--k", "1"], ["--demo"]]) {
    const [js, py] = [run(process.execPath, [cli, ...args]), run("python3", [python, ...args])];
    assert.deepEqual([js.status, js.stdout], [py.status, py.stdout]);
    if (args[0] === "--demo") assert.match(js.stderr, /github\.com\/danielfullsite\/memora-checks/);
    if (js.status === 2 || args[0] === "--demo") continue;
    const json = [run(process.execPath, [cli, ...args, "--json"]), run("python3", [python, ...args, "--json"])];
    assert.deepEqual(JSON.parse(json[0].stdout), JSON.parse(json[1].stdout));
  }
});

test("CSV matches Python for the demo and real files without changing exit codes", () => {
  const a = file("csv-before.jsonl", before), b = file("csv-after.jsonl", after);
  for (const [args, status] of [[["--demo"], 0], [[a, b, "--k=2"], 1]]) {
    const flags = [...args, "--format", "csv"];
    const js = run(process.execPath, [cli, ...flags]), py = run("python3", [python, ...flags]);
    assert.equal(js.status, status);
    assert.deepEqual([js.status, js.stdout], [py.status, py.stdout]);
    assert.match(js.stdout, /question.*status.*lost_ids.*gained_ids.*rank_before.*rank_after/);
    assert.match(js.stdout, /"worse"/);
  }
});

test("HTML writes the shared demo and escapes question and source IDs", () => {
  const output = join(dir, "ranked.html");
  const format = ["--format", "html", "--output", output];
  const demo = run(process.execPath, [cli, "--demo", ...format]);
  assert.deepEqual([demo.status, demo.stdout, demo.stderr], [0, "", ""]);
  const page = readFileSync(output, "utf8");
  assert.match(page, /^<!doctype html>/);
  assert.match(page, /<div class="case worse">/);
  assert.match(page, /<h4>before<\/h4>.*<h4>after<\/h4>/);
  assert.match(page, /<li class="hit"[^>]*>returns-v2<\/li>/);
  assert.match(page, /<details><summary>All 2 questions<\/summary>/);

  const id = "<question>&", source = '<source "quoted">';
  const a = file("html-before.jsonl", [
    { id, relevant: [source], retrieved: [source] },
    { id: "unlabeled", retrieved: ["old"] },
  ]);
  const b = file("html-after.jsonl", [
    { id, relevant: [source], retrieved: [] },
    { id: "unlabeled", retrieved: ["new"] },
  ]);
  const comparison = run(process.execPath, [cli, a, b, "--k", "1", ...format]);
  assert.deepEqual([comparison.status, comparison.stdout, comparison.stderr], [1, "", ""]);
  const changed = readFileSync(output, "utf8");
  assert.match(changed, /&lt;question&gt;&amp;/);
  assert.match(changed, /&lt;source &quot;quoted&quot;&gt;/);
  assert.match(changed, /<li class="gone"[^>]*>old<\/li>/);
  assert.doesNotMatch(changed, /<question>|<source /);
});

test("HTML needs an output path and cannot be combined with JSON", () => {
  const missing = run(process.execPath, [cli, "--demo", "--format", "html"]);
  assert.equal(missing.status, 2);
  assert.match(missing.stderr, /--format html needs --output/);

  const mixed = run(process.execPath, [cli, "--demo", "--format", "html", "--json"]);
  assert.equal(mixed.status, 2);
  assert.match(mixed.stderr, /choose --json or --format html/);
});

test("HTML matches Python for the demo and ranked logs", () => {
  const pythonCommand = process.platform === "win32" ? "python" : "python3";
  const a = file("html-parity-before.jsonl", before);
  const b = file("html-parity-after.jsonl", after);
  const nodeOutput = join(dir, "node-report.html");
  const pythonOutput = join(dir, "python-report.html");
  for (const args of [["--demo"], [a, b, "--k", "2"]]) {
    const flags = [...args, "--format", "html", "--output"];
    const js = run(process.execPath, [cli, ...flags, nodeOutput]);
    const py = run(pythonCommand, [python, ...flags, pythonOutput]);
    assert.equal(js.status, py.status, py.stderr);
    assert.equal(readFileSync(nodeOutput, "utf8"), readFileSync(pythonOutput, "utf8").replaceAll("\r\n", "\n"));
  }
});

test("own files, several runs and the job summary match Python", { skip: run("python3", ["--version"]).error && "needs python3" }, () => {
  const report = (name, index, ids, ok) => {
    const row = { query_id: 7, gold: ["x"], got: { ids }, ok, topic: "law" };
    writeFileSync(join(dir, name), JSON.stringify({ index, rows: [row] }, null, 2));
    return join(dir, name);
  };
  const folder = (name, seed) => {
    mkdirSync(join(dir, name));
    let state = seed;
    const random = (limit) => (state = (state * 48271) % 2147483647) % limit;
    const ids = () => "abcde".split("").filter(() => random(2)).sort(() => random(3) - 1);
    for (let i = 0; i < 3; i++)
      file(`${name}/${i}.jsonl`, [
        ...Array.from({ length: 40 }, (_, n) => ({ id: `q${n}`, relevant: ["a", "b"].slice(n % 2), retrieved: n % 3 ? ids() : ["b"], group: `g${n % 4}` })),
        { id: "quiet", abstain: true, retrieved: random(2) ? ["a"] : [] },
        { id: "no labels", retrieved: ids() },
      ]);
    return join(dir, name);
  };
  const [a, b, c] = [report("x.json", "v1", ["x"], true), report("y.json", "v1", ["y"], false), report("z.json", "v2", ["y"], false)];
  const names = "rows=rows,id=query_id,relevant=gold,retrieved=got.ids,group=topic";
  const calls = [
    [a, b, "--k", "1", "--fields", names, "--same", "index"],
    [a, c, "--k", "1", "--fields", names, "--same", "index"],
    [a, c, "--k", "1", "--fields", names, "--same", "model"],
    [a, b, "--fields", "rows=rows,id=query_id,hit=ok"],
    [a, b, "--fields", "rows=rows,id=query_id,hit=gold"],
    [a, b, "--fields", "rows=index,id=query_id,hit=ok"],
    [a, b, "--fields", "rows=rows,id=nope,hit=ok"],
    [a, b, "--fields", "id"],
    [a, b, "--fields", "names=x", "--k", "1"],
    [a, b, "--fields=rows=rows,id=query_id,hit=ok", "--report-only", "--github-summary"],
  ];
  const plus = file("plus.jsonl", [{ id: "q", relevant: "x", retrieved: ["x"] }, { id: "old", relevant: ["x"], retrieved: ["x"] }]);
  const minus = file("minus.jsonl", [{ id: "q", relevant: ["x"], retrieved: ["y"] }, { id: "b", relevant: 3, retrieved: [3] }, { id: "a", retrieved: [] }]);
  calls.push([plus, minus, "--k", "1"], [plus, minus, "--k", "1", "--common"], [plus, a, "--k", "1", "--common"]);
  calls.push([plus, file("other.jsonl", [{ id: "z", retrieved: [] }]), "--k", "1", "--common"]);
  for (let seed = 1; seed < 25; seed++) calls.push([folder(`before${seed}`, seed), folder(`after${seed}`, seed + 99), "--k", String((seed % 3) + 1)]);
  const statuses = new Set();
  for (const args of calls)
    for (const extra of [[], ["--json"]]) {
      const both = [[process.execPath, cli], ["python3", python]].map(([command, script], i) => {
        const summary = join(dir, `summary${i}.md`);
        writeFileSync(summary, "");
        const out = normalize(spawnSync(command, [script, ...args, ...extra], { encoding: "utf8", env: { ...process.env, GITHUB_STEP_SUMMARY: summary } }));
        const printed = extra.length && out.status !== 2 ? JSON.parse(out.stdout) : out.stdout;
        return [out.status, printed, out.stderr, readFileSync(summary, "utf8").replaceAll("\r\n", "\n")];
      });
      assert.deepEqual(both[0], both[1], args.join(" "));
      statuses.add(both[0][0]);
    }
  assert.deepEqual([...statuses].sort(), [0, 1, 2]);
});

test("record saves what a retriever returns, in order", async () => {
  const path = join(dir, "r.jsonl");
  await record(path, { "¿a?": ["x"] }, async () => ["x", 2]);
  assert.deepEqual([...(await load(path))], [["¿a?", { expected: ["x"], retrieved: ["x", "2"], abstain: false, group: null }]]);
  await record(path, ["a", "b", "a"], (question) => [question]);
  assert.equal(readFileSync(path, "utf8"), '{"id":"a","retrieved":["a"]}\n{"id":"b","retrieved":["b"]}\n');
});

test("refuses what it cannot compare", () => {
  assert.throws(() => parse('{"id":"q","retrieved":[9007199254740993]}'), /too large for JavaScript/);
  assert.throws(() => parse('{"id":"q","retrieved":["a"]}\n{"id":"q","retrieved":["a"]}'), /line 2 repeats an id/);
  assert.throws(() => parse("{"), /line 1 is not valid JSON/);
  const one = parse('{"id":"q","relevant":["a"],"retrieved":["a"]}');
  assert.throws(() => compare(one, parse('{"id":"q","relevant":["b"],"retrieved":["a"]}'), 1), /changed between the two runs/);
  assert.throws(() => compare(one, parse('{"id":"other","retrieved":["a"]}'), 1), /same questions/);
});

test("the older first-result check still works, and a .jsonl file asks for --k", () => {
  const c = join(dir, "c.json");
  writeFileSync(c, JSON.stringify([{ question: "q", expected: "x", actual: "x" }]));
  assert.equal(run(process.execPath, [cli, c, c, "--json", "--no-telemetry"]).status, 0);
  const asked = run(process.execPath, [cli, join(dir, "a.jsonl"), join(dir, "b.jsonl")]);
  assert.equal(asked.status, 2);
  assert.match(asked.stderr, /add --k/);
});

test("baseline-from-git compares the current file with its committed version", () => {
  const root = mkdtempSync(join(tmpdir(), "memora-git-"));
  const candidate = join(root, "results [1].jsonl");
  writeFileSync(candidate, JSON.stringify({ id: "q", relevant: ["a"], retrieved: ["a"] }) + "\n");
  assert.equal(spawnSync("git", ["init", "-q", "-b", "main", root]).status, 0);
  assert.equal(spawnSync("git", ["add", "."], { cwd: root }).status, 0);
  assert.equal(spawnSync("git", ["-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "initial"], { cwd: root }).status, 0);
  writeFileSync(candidate, JSON.stringify({ id: "q", relevant: ["a"], retrieved: ["b"] }) + "\n");
  const args = ["--baseline-from-git", "HEAD", candidate, "--k", "1"];
  const js = run(process.execPath, [cli, ...args]);
  const py = process.platform === "win32"
    ? run("py", ["-3", python, ...args])
    : run(pythonCommand, [python, ...args]);
  assert.deepEqual([js.status, js.stdout], [1, py.stdout]);
  assert.match(js.stdout, /WORSE q: lost a \(rank 1 -> not returned\)/);
  rmSync(root, { recursive: true, force: true });
});

test("baseline-from-git reads the right file inside a git hook", () => {
  const root = mkdtempSync(join(tmpdir(), "memora-git-"));
  const candidate = join(root, "data", "results.jsonl");
  const line = (retrieved) => JSON.stringify({ id: "q", relevant: ["x"], retrieved }) + "\n";
  mkdirSync(join(root, "data"));
  // The file with the same name at the top of the repository would be the wrong baseline.
  writeFileSync(join(root, "results.jsonl"), line(["y", "z", "x"]));
  writeFileSync(candidate, line(["x", "y"]));
  assert.equal(spawnSync("git", ["init", "-q", root]).status, 0);
  assert.equal(spawnSync("git", ["add", "."], { cwd: root }).status, 0);
  assert.equal(spawnSync("git", ["-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "initial"], { cwd: root }).status, 0);
  writeFileSync(candidate, line(["y", "z", "x"]));
  const args = [cli, "--baseline-from-git", "HEAD", candidate, "--k", "2"];
  const js = spawnSync(process.execPath, args, { encoding: "utf8", env: { ...process.env, GIT_DIR: join(root, ".git") } });
  assert.deepEqual([js.status, js.stderr], [1, ""]);
  assert.match(js.stdout, /WORSE q: lost x \(rank 1 -> rank 3\)/);
  rmSync(root, { recursive: true, force: true });
});

test("baseline-from-git reads a committed file larger than 1 MB", () => {
  const root = mkdtempSync(join(tmpdir(), "memora-git-"));
  const candidate = join(root, "results.jsonl");
  const note = "x".repeat(2 ** 20);
  const line = (retrieved) => JSON.stringify({ id: "q", relevant: ["a"], retrieved, note }) + "\n";
  writeFileSync(candidate, line(["a"]));
  assert.equal(spawnSync("git", ["init", "-q", root]).status, 0);
  assert.equal(spawnSync("git", ["add", "."], { cwd: root }).status, 0);
  assert.equal(spawnSync("git", ["-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "initial"], { cwd: root }).status, 0);
  writeFileSync(candidate, line(["b"]));
  const js = run(process.execPath, [cli, "--baseline-from-git", "HEAD", candidate, "--k", "1"]);
  assert.deepEqual([js.status, js.stderr], [1, ""]);
  assert.match(js.stdout, /WORSE q: lost a \(rank 1 -> not returned\)/);
  rmSync(root, { recursive: true, force: true });
});

test("first-result check names the differing question index and both questions", () => {
  const baseline = [
    { question: "First?", expected: "a", actual: "a" },
    { question: "Second?", expected: "b", actual: "b" },
    { question: "Third?", expected: "c", actual: "c" },
  ];
  const candidate = [
    { question: "First?", expected: "a", actual: "a" },
    { question: "Third?", expected: "c", actual: "c" },
    { question: "Second?", expected: "b", actual: "b" },
  ];

  assert.throws(
    () => check(baseline, candidate),
    /Question order differs at index 1 \(Case 2\).*"Second\?".*"Third\?"/,
  );

  const a = join(dir, "question-order-baseline.json");
  const b = join(dir, "question-order-candidate.json");
  writeFileSync(a, JSON.stringify(baseline));
  writeFileSync(b, JSON.stringify(candidate));
  const cliResult = run(process.execPath, [cli, a, b, "--no-telemetry"]);
  assert.equal(cliResult.status, 2);
  assert.match(cliResult.stderr, /index 1/);
  assert.match(cliResult.stderr, /"Second\?"/);
  assert.match(cliResult.stderr, /"Third\?"/);
});

test("ranked candidates match Python for text, CSV, JSON, and the loss gate", () => {
  const baseline = file("against-base.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["a"] },
    { id: "kept", relevant: ["b"], retrieved: ["b"] },
  ]);
  const a = file("against-a.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["x"] },
    { id: "kept", relevant: ["b"], retrieved: ["b"] },
  ]);
  const b = file("against-b.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["x"] },
    { id: "kept", relevant: ["b"], retrieved: ["x"] },
  ]);
  const args = [baseline, "--against", a, b, "--k", "1", "--labels", "A,B", "--max-lost", "1"];
  for (const format of [[], ["--format", "csv"], ["--json"]]) {
    const js = run(process.execPath, [cli, ...args, ...format]);
    const py = run("python3", [python, ...args, ...format]);
    assert.equal(js.status, 1, js.stderr);
    assert.equal(py.status, 1, py.stderr);
    if (format.includes("--json")) assert.deepEqual(JSON.parse(js.stdout), JSON.parse(py.stdout));
    else assert.equal(js.stdout, py.stdout);
  }
  assert.equal(run(process.execPath, [cli, ...args, "--report-only"]).status, 0);
});

test("ranked candidates write text, CSV, and JSON to --output matching Python", () => {
  const pythonCommand = process.platform === "win32" ? "python" : "python3";
  const baseline = file("against-out-base.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["a"] },
    { id: "kept", relevant: ["b"], retrieved: ["b"] },
  ]);
  const a = file("against-out-a.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["x"] },
    { id: "kept", relevant: ["b"], retrieved: ["b"] },
  ]);
  const b = file("against-out-b.jsonl", [
    { id: "lost", relevant: ["a"], retrieved: ["x"] },
    { id: "kept", relevant: ["b"], retrieved: ["x"] },
  ]);
  const args = [baseline, "--against", a, b, "--k", "1", "--labels", "A,B", "--max-lost", "1"];
  for (const [name, format] of [["text", []], ["csv", ["--format", "csv"]], ["json", ["--json"]]]) {
    const nodeOutput = join(dir, `against-node-${name}.out`);
    const pythonOutput = join(dir, `against-python-${name}.out`);
    const js = run(process.execPath, [cli, ...args, ...format, "--output", nodeOutput]);
    const py = run(pythonCommand, [python, ...args, ...format, "--output", pythonOutput]);
    assert.deepEqual([js.status, js.stdout, js.stderr], [1, "", ""]);
    assert.equal(py.status, 1, py.stderr);
    const nodeText = readFileSync(nodeOutput, "utf8");
    const pythonText = readFileSync(pythonOutput, "utf8").replaceAll("\r\n", "\n");
    if (format.includes("--json")) assert.deepEqual(JSON.parse(nodeText), JSON.parse(pythonText));
    else assert.equal(nodeText, pythonText);
  }
  const reportOnlyOut = join(dir, "against-node-report-only.txt");
  const reportOnly = run(process.execPath, [cli, ...args, "--output", reportOnlyOut, "--report-only"]);
  assert.deepEqual([reportOnly.status, reportOnly.stdout, reportOnly.stderr], [0, "", ""]);
});

test("Markdown demo prints a pasteable table with no next-step message", () => {
  const flags = ["--demo", "--format", "markdown"];
  const result = run(process.execPath, [cli, ...flags]);
  assert.deepEqual([result.status, result.stderr], [0, ""]);
  assert.equal(result.stdout, [
    "recall@2: 0.5 before, 0.5 after (2 questions); 1 worse, 1 better, 0 mixed, 0 lower",
    "",
    "| question | status | lost | gained | rank before | rank after |",
    "| --- | --- | --- | --- | --- | --- |",
    '| refund window? | worse | ["returns-v2"] | [] | 1 | 3 |',
    '| download an invoice? | better | [] | ["billing"] | 3 | 1 |',
    "",
  ].join("\n"));
  const py = run(pythonCommand, [python, ...flags]);
  assert.deepEqual([py.status, py.stdout, py.stderr], [0, result.stdout, ""]);
});

test("Markdown keeps CSV row order, empty ranks, and escapes pipe cells", () => {
  const a = file("md-before.jsonl", [
    { id: "why | now?", relevant: ["a|b"], retrieved: ["a|b"] },
    { id: "stays", relevant: ["c"], retrieved: ["c"] },
    { id: "unlabeled", retrieved: ["old"] },
  ]);
  const b = file("md-after.jsonl", [
    { id: "stays", relevant: ["c"], retrieved: ["c"] },
    { id: "unlabeled", retrieved: ["new"] },
    { id: "why | now?", relevant: ["a|b"], retrieved: [] },
  ]);
  const flags = [a, b, "--k", "1", "--format", "markdown"];
  const expected = [
    "recall@1: 1.0 before, 0.5 after (2 questions); 1 worse, 0 better, 0 mixed, 0 lower",
    "",
    "| question | status | lost | gained | rank before | rank after |",
    "| --- | --- | --- | --- | --- | --- |",
    '| why \\| now? | worse | ["a\\|b"] | [] | 1 |  |',
    '| stays | same | [] | [] | 1 | 1 |',
    '| unlabeled |  | ["old"] | ["new"] |  |  |',
    "",
  ].join("\n");
  const stdout = run(process.execPath, [cli, ...flags]);
  assert.deepEqual([stdout.status, stdout.stdout, stdout.stderr], [1, expected, ""]);
  const py = run(pythonCommand, [python, ...flags]);
  assert.deepEqual([py.status, py.stdout, py.stderr], [1, expected, ""]);
  const output = join(dir, "ranked.md");
  const saved = run(process.execPath, [cli, ...flags, "--output", output]);
  assert.deepEqual([saved.status, saved.stdout, saved.stderr], [1, "", ""]);
  assert.equal(readFileSync(output, "utf8"), expected);
  assert.equal(run(process.execPath, [cli, ...flags, "--report-only"]).status, 0);
});

test("Markdown candidate table preserves labels and honors output and loss gate", () => {
  const base = file("md-base.jsonl", [{ id: "q", relevant: ["a"], retrieved: ["a"] }]);
  const a = file("md-a.jsonl", [{ id: "q", relevant: ["a"], retrieved: [] }]);
  const b = file("md-b.jsonl", [{ id: "q", relevant: ["a"], retrieved: ["a"] }]);
  const flags = [base, "--against", a, b, "--k", "1", "--labels", "A|B,C", "--format", "markdown"];
  const expected = [
    `baseline ${base}, 2 candidates, 1 scored questions`,
    "",
    "| candidate | recall before | recall after | worse | better | mixed | lower |",
    "| --- | --- | --- | --- | --- | --- | --- |",
    "| A\\|B | 1.0 | 0.0 | 1 | 0 | 0 | 0 |",
    "| C | 1.0 | 1.0 | 0 | 0 | 0 | 0 |",
    "",
  ].join("\n");
  const result = run(process.execPath, [cli, ...flags]);
  assert.deepEqual([result.status, result.stdout, result.stderr], [1, expected, ""]);
  const py = run(pythonCommand, [python, ...flags]);
  assert.deepEqual([py.status, py.stdout, py.stderr], [1, expected, ""]);
  const output = join(dir, "against.md");
  const saved = run(process.execPath, [cli, ...flags, "--output", output, "--report-only"]);
  assert.deepEqual([saved.status, saved.stdout, saved.stderr], [0, "", ""]);
  assert.equal(readFileSync(output, "utf8"), expected);
});

test("Markdown and JSON flags conflict", () => {
  const result = run(process.execPath, [cli, "--demo", "--format", "markdown", "--json"]);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /choose --json or --format markdown, not both/);
  assert.equal(result.stdout, "");
});

test("demo JSON prints the result as JSON", () => {
  const result = run(process.execPath, [cli, "--demo", "--json"]);
  assert.equal(result.status, 0);
  assert.equal(result.stderr, "");
  const parsed = JSON.parse(result.stdout);
  assert.deepEqual([parsed.k, parsed.scored], [2, 2]);
  assert.deepEqual(parsed.worse[0].lost, [{ source: "returns-v2", before: 1, after: 3 }]);
});

test("mismatched questions name missing counts, JSON examples, and --common like Python", () => {
  const pythonCommand = process.platform === "win32" ? "python" : "python3";
  const qFirst = 'only in "first"\nline 2';
  const qSecond = "only in 'second'";
  const a = file("mismatch-a.jsonl", [
    { id: "shared", relevant: ["x"], retrieved: ["x"] },
    { id: qFirst, relevant: ["x"], retrieved: ["x"] },
    { id: "later first", relevant: ["x"], retrieved: ["x"] },
  ]);
  const b = file("mismatch-b.jsonl", [
    { id: "shared", relevant: ["x"], retrieved: ["x"] },
    { id: qSecond, relevant: ["x"], retrieved: ["x"] },
  ]);
  const subset = file("mismatch-subset.jsonl", [
    { id: "shared", relevant: ["x"], retrieved: ["x"] },
  ]);

  const bothExpected =
    "Cannot compare: the two runs do not hold the same questions: " +
    `2 only in the first (such as ${JSON.stringify(qFirst)}), ` +
    `1 only in the second (such as ${JSON.stringify(qSecond)}). ` +
    "Use --common to compare the ones they share\n";
  const oneSideExpected =
    "Cannot compare: the two runs do not hold the same questions: " +
    `2 only in the first (such as ${JSON.stringify(qFirst)}), ` +
    "0 only in the second. " +
    "Use --common to compare the ones they share\n";

  for (const [args, expected] of [
    [[a, b, "--k", "1"], bothExpected],
    [[a, subset, "--k", "1"], oneSideExpected],
  ]) {
    const js = run(process.execPath, [cli, ...args]);
    const py = run(pythonCommand, [python, ...args]);
    assert.deepEqual([js.status, js.stdout, js.stderr.replaceAll("\r\n", "\n")], [2, "", expected]);
    assert.deepEqual([py.status, py.stdout, py.stderr.replaceAll("\r\n", "\n")], [2, "", expected]);
  }
});

test("HTML candidate reports match Python and escape names", () => {
  const base = file("base<name>.jsonl", [{ id: "q", relevant: ["a"], retrieved: ["a"] }]);
  const a = file("html-a.jsonl", [{ id: "q", relevant: ["a"], retrieved: [] }]);
  const b = file("html-b.jsonl", [{ id: "q", relevant: ["a"], retrieved: ["a"] }]);
  for (const candidates of [[a], [a, b]]) {
    const flags = [base, "--against", ...candidates, "--k", "1", "--labels", candidates.length === 1 ? "<first>" : "<first>,second", "--format", "html", "--report-only"];
    const jsPath = join(dir, "node.html");
    const pyPath = join(dir, "python.html");
    const js = run(process.execPath, [cli, ...flags, "--output", jsPath]);
    const py = run(process.platform === "win32" ? "python" : "python3", [python, ...flags, "--output", pyPath]);
    assert.deepEqual([js.status, js.stderr, py.status, py.stderr], [0, "", 0, ""]);
    const html = readFileSync(jsPath, "utf8").replaceAll("\r\n", "\n");
    assert.equal(html, readFileSync(pyPath, "utf8").replaceAll("\r\n", "\n"));
    assert.match(html, /&lt;first&gt;/);
    assert.match(html, /base&lt;name&gt;/);
  }
});

test("several runs: Python and Node.js agree on drops that are partial, uneven, or not proven", () => {
  const [a, b] = ["runs-a", "runs-b"].map((name) => join(dir, name));
  const write = (folder, runs, hit) => {
    mkdirSync(folder);
    for (let run = 0; run < runs; run++)
      writeFileSync(
        join(folder, `${run}.jsonl`),
        Array.from({ length: 60 }, (_, i) => {
          const found = ["x", "é", "z"].filter((_, s) => run < hit(i, s));
          if (i % 10 === 9) return { id: `q${i}`, abstain: true, retrieved: found.slice(0, 1) };
          return { id: `q${i}`, group: `g${i % 3}`, ...(i % 10 !== 8 && { relevant: ["x", "é", "z"] }), retrieved: [...found, "other"] };
        }).map((row) => JSON.stringify(row)).join("\n"),
      );
  };
  write(a, 5, (i, s) => (i * 7 + s * 5) % 6);
  write(b, 4, (i, s) => 5 - ((i * 7 + s * 5) % 6));
  for (const extra of [[], ["--json"], ["--format", "csv"], ["--format", "html", "--output", join(dir, "runs.html")]]) {
    const args = [a, b, "--k", "4", ...extra];
    const seen = [[process.execPath, [cli, ...args]], [pythonCommand, [python, ...args]]].map(([command, list]) => {
      const { status, stdout, stderr } = run(command, list);
      return { status, stderr, out: extra.includes("html") ? readFileSync(join(dir, "runs.html"), "utf8") : extra[0] === "--json" ? JSON.parse(stdout) : stdout };
    });
    assert.deepEqual(seen[0], seen[1]);
    if (extra[0] === "--json") for (const key of ["worse", "better", "mixed", "weaker", "unstable"]) assert.ok(seen[0].out[key].length, key);
  }
});

test("several runs: Python and Node.js list number-like sources in the same order", () => {
  const folders = ["ids-a", "ids-b"].map((name) => join(dir, name));
  for (const [folder, hit] of [[folders[0], 3], [folders[1], 1]]) {
    mkdirSync(folder);
    for (let run = 0; run < 3; run++)
      writeFileSync(join(folder, `${run}.jsonl`), JSON.stringify({ id: "q", relevant: [2, 10], retrieved: run < hit ? [2, 10] : [9] }));
  }
  const seen = [[process.execPath, [cli, ...folders, "--k", "2"]], [pythonCommand, [python, ...folders, "--k", "2"]]]
    .map(([command, list]) => run(command, list).stdout);
  assert.equal(seen[0], seen[1]);
  assert.match(seen[0], /WEAKER q: 10 in 3 of 3 runs before, 1 of 3 after\n {2}WEAKER q: 2 in/);
});
