// node --test javascript/test/ranked.test.mjs
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { compare, load, parse, record, text } from "../src/ranked.js";

const cli = fileURLToPath(new URL("../cli/check.js", import.meta.url));
const python = fileURLToPath(new URL("../../python/memora_checks/ranked.py", import.meta.url));
const dir = mkdtempSync(join(tmpdir(), "memora-ranked-"));
test.after(() => rmSync(dir, { recursive: true, force: true }));
const file = (name, rows) => {
  writeFileSync(join(dir, name), rows.map((row) => JSON.stringify(row)).join("\n"));
  return join(dir, name);
};
const run = (command, args) => spawnSync(command, args, { encoding: "utf8" });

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
    if (js.status === 2 || args[0] === "--demo") continue;
    const json = [run(process.execPath, [cli, ...args, "--json"]), run("python3", [python, ...args, "--json"])];
    assert.deepEqual(JSON.parse(json[0].stdout), JSON.parse(json[1].stdout));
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
        const out = spawnSync(command, [script, ...args, ...extra], { encoding: "utf8", env: { ...process.env, GITHUB_STEP_SUMMARY: summary } });
        const printed = extra.length && out.status !== 2 ? JSON.parse(out.stdout) : out.stdout;
        return [out.status, printed, out.stderr, readFileSync(summary, "utf8")];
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

test("different question order names the first mismatch", () => {
  const a = join(dir, "order-a.json"), b = join(dir, "order-b.json");
  const rows = (order) => order.map((question) => ({ question, expected: "x", actual: "x" }));
  writeFileSync(a, JSON.stringify(rows(["alpha", "bravo", "charlie"])));
  writeFileSync(b, JSON.stringify(rows(["alpha", "charlie", "bravo"])));
  const res = run(process.execPath, [cli, a, b, "--no-telemetry"]);
  assert.equal(res.status, 2);
  assert.match(res.stderr, /Index 1: baseline question "bravo" does not match candidate question "charlie"\. Use the same question order in both files\./);
});

test("the older first-result check still works, and a .jsonl file asks for --k", () => {
  const c = join(dir, "c.json");
  writeFileSync(c, JSON.stringify([{ question: "q", expected: "x", actual: "x" }]));
  assert.equal(run(process.execPath, [cli, c, c, "--json", "--no-telemetry"]).status, 0);
  const asked = run(process.execPath, [cli, join(dir, "a.jsonl"), join(dir, "b.jsonl")]);
  assert.equal(asked.status, 2);
  assert.match(asked.stderr, /add --k/);
});
