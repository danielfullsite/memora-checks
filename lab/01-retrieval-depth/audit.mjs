// Independent recount from frozen rankings. Run with Node.js 20+ from any directory.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const models = ["mpnet", "l6_fp32", "l12", "bge"];
const sizes = { scifact: 300, nfcorpus: 323, arguana: 1401, scidocs: 1000, fiqa: 648 };
const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const load = (name) => JSON.parse(read(`../../research/${name}.json`));

function validate(ids, size) {
  assert.ok(Array.isArray(ids) && ids.length === size && size > 0);
  assert.ok(ids.every((id) => typeof id === "string" && id.length > 0));
  assert.equal(new Set(ids).size, size, "duplicate ID");
}

function queries(corpus) {
  const gold = load(`rank-v4/${corpus}.bm25`);
  const baseline = load(`rank-v4/${corpus}`);
  const candidates = load(`rank-v5/${corpus}`);
  const ids = gold.map((q) => q.id);
  validate(ids, sizes[corpus]);
  for (const run of [baseline, candidates]) {
    assert.deepEqual(new Set(Object.keys(run)), new Set(ids), corpus);
  }
  return gold.map(({ id, gold }) => {
    const dense = baseline[id].dense;
    const runs = candidates[id];
    validate(gold, gold.length);
    validate(dense, 20);
    for (const model of models) validate(runs[model], 20);
    return { judged: new Set(gold), dense, runs };
  });
}

function recount(rows, model, k) {
  let before = 0, after = 0, lost = 0, gained = 0;
  let initialLost = 0, recovered = 0, sameDoc = 0;
  for (const { judged, dense, runs } of rows) {
    const relevant = (doc) => judged.has(doc);
    const candidate = runs[model].slice(0, k);
    const wasHit = dense.slice(0, k).some(relevant);
    const isHit = candidate.some(relevant);
    if (wasHit) before++;
    if (isHit) after++;
    if (wasHit && !isHit) lost++;
    if (!wasHit && isHit) gained++;

    // Keep the top-3 loss cohort fixed even as the comparison depth grows.
    const original = dense.slice(0, 3).filter(relevant);
    if (!original.length || candidate.slice(0, 3).some(relevant)) continue;
    initialLost++;
    if (isHit) recovered++;
    if (original.some((doc) => candidate.includes(doc))) sameDoc++;
  }
  return [rows.length, before, after, lost, gained, initialLost, recovered,
    sameDoc, initialLost - recovered];
}

const [header, ...lines] = read("results.csv").replace(/\r?\n$/, "").split(/\r?\n/);
assert.equal(header, "model,corpus,k,n,before,after,lost,gained,initial_lost,recovered,same_doc,missing");
const published = new Map();
for (const line of lines) {
  const key = line.split(",", 3).join(",");
  assert.ok(!published.has(key), `duplicate row: ${key}`);
  published.set(key, line);
}

const groups = Object.keys(sizes).map((name) => [name, queries(name)]);
groups.push(["all", groups.flatMap(([, rows]) => rows)]);
for (const [corpus, rows] of groups) {
  for (const model of models) {
    for (const k of [3, 6, 10, 20]) {
      const key = [model, corpus, k].join(",");
      assert.ok(published.has(key), `missing row: ${key}`);
      assert.equal(published.get(key), [key, ...recount(rows, model, k)].join(","), key);
      published.delete(key);
    }
  }
}
assert.equal(published.size, 0, "unexpected rows in results.csv");
console.log(`Verified all ${lines.length} rows of results.csv from frozen rankings.`);
