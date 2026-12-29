// SPDX-License-Identifier: Apache-2.0
// Show which questions got worse between two retrieval runs. Same rules and output as python/memora_checks/ranked.py.
// No dependencies, no network.
import { appendFile, readdir, readFile, stat, writeFile } from "node:fs/promises";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { basename, dirname, extname, join } from "node:path";
import { tmpdir } from "node:os";
import { parseArgs } from "node:util";
import { htmlReport, style, escape, times } from "./ranked-html.js";

const KINDS = ["worse", "better", "mixed", "lower"];

/**
 * Ask your retriever every question and save the ranked source IDs, one JSON line each.
 * Pass { question: [expected source, ...] } or a Map, or only the questions if you have no expected sources yet.
 * A single expected source needs no list.
 */
export async function record(path, cases, retrieve) {
  const labeled = cases instanceof Map || typeof cases?.[Symbol.iterator] !== "function";
  const entries = cases instanceof Map ? [...cases] : labeled ? Object.entries(cases) : [...new Set(cases)].map((id) => [id]);
  let lines = "";
  for (const [id, expected] of entries) {
    const where = `question ${JSON.stringify(id)}`;
    const single = typeof expected === "string" || Number.isInteger(expected);
    const row = labeled ? { id, relevant: recorded(single ? [expected] : expected, `${where}: relevant`) } : { id };
    lines += JSON.stringify({ ...row, retrieved: recorded(await retrieve(id), `${where}: retrieved`, true) }) + "\n";
  }
  await writeFile(path, lines);
}

// The IDs as they are, checked by the rules for reading the file again. Text is iterable too, letter by letter.
function recorded(value, where, gaps) {
  const list = typeof value !== "string" && typeof value?.[Symbol.iterator] === "function" ? [...value] : value;
  ids(list, where, gaps);
  return list;
}

function ids(value, where, gaps = false) {
  if (!Array.isArray(value)) throw new Error(`${where} must be a list of IDs`);
  return value.map((item) => {
    if (gaps && item === null) return null;
    // JSON.parse rounds larger integers, so two different IDs could look the same.
    if (Number.isInteger(item) && !Number.isSafeInteger(item))
      throw new Error(`${where} holds a number too large for JavaScript. Write it as text`);
    if (!(typeof item === "string" && item) && !Number.isInteger(item))
      throw new Error(`${where} holds something that is not an ID`);
    return String(item);
  });
}

function first(row, ...names) {
  const name = names.find((n) => Object.hasOwn(row, n));
  return name === undefined ? null : row[name];
}

// Python sorts text by code point. The default order here is by UTF-16 unit.
function byCodePoint(a, b) {
  const [x, y] = [[...a], [...b]];
  for (let i = 0; i < Math.min(x.length, y.length); i++)
    if (x[i] !== y[i]) return x[i].codePointAt(0) - y[i].codePointAt(0);
  return x.length - y.length;
}

// A file that says only whether each question was answered well, true or false, gets this one source.
const HIT = "(hit)";
const FIELDS = ["rows", "id", "relevant", "retrieved", "hit", "group", "abstain"];
const isObject = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const at = (value, path) =>
  path.split(".").reduce((inner, name) => (isObject(inner) && Object.hasOwn(inner, name) ? inner[name] : null), value);

/** The questions of a file, numbered, and what the file says about the run itself. */
function document(content, fields) {
  let whole = null;
  try {
    whole = JSON.parse(content);
  } catch {
    // JSON Lines.
  }
  if (Array.isArray(whole) || fields.rows) {
    const rows = fields.rows ? at(whole, fields.rows) : whole;
    if (!Array.isArray(rows)) throw new Error(`no list of questions in ${fields.rows}`);
    return [rows.map((row, index) => [index + 1, row]), isObject(whole) ? whole : {}];
  }
  const rows = [];
  for (const [index, line] of content.split(/\r\n|\n|\r/).entries()) {
    if (!line.trim()) continue;
    try {
      rows.push([index + 1, JSON.parse(line)]);
    } catch {
      throw new Error(`line ${index + 1} is not valid JSON`);
    }
  }
  return [rows, rows.map(([, row]) => row).find((row) => isObject(row) && row.event === "run") ?? {}];
}

function renamed(original, number, fields) {
  const row = { ...original };
  for (const [ours, theirs] of Object.entries(fields)) {
    const value = ours === "rows" || ours === "hit" ? null : at(original, theirs);
    if (value !== null) row[ours] = value;
    else if (["id", "relevant", "retrieved"].includes(ours)) throw new Error(`line ${number} has no ${theirs}`);
  }
  if (fields.id && Number.isSafeInteger(row.id)) row.id = String(row.id);
  if (fields.hit) {
    const hit = at(original, fields.hit);
    if (![true, false, 1, 0].includes(hit)) throw new Error(`line ${number}: ${fields.hit} must be true or false, or 1 or 0`);
    Object.assign(row, { relevant: [HIT], retrieved: hit ? [HIT] : [] });
  }
  return row;
}

/**
 * Read JSON Lines text, or a JSON list. A line with an "event" other than "question" is skipped (run logs).
 * `expected` is null when the line names no expected sources at all.
 * Pass fields if your file uses other names: { id: "query_id", relevant: "gold", retrieved: "ids" }. Dots reach
 * inside. `rows` is where the list sits in a JSON file, `hit` a true or false per question instead of sources.
 */
export function parse(content, fields = {}) {
  if (Object.keys(fields).some((name) => !FIELDS.includes(name)))
    throw new Error("fields are rows, id, relevant, retrieved, hit, group and abstain");
  if (fields.hit && (fields.relevant || fields.retrieved))
    throw new Error("name hit, or relevant and retrieved, not both");
  const rows = new Map();
  for (const [number, original] of document(content, fields)[0]) {
    const at = `line ${number}`;
    if (!isObject(original)) throw new Error(`${at} is not a JSON object`);
    if (Object.hasOwn(original, "event") && original.event !== "question") continue;
    const row = Object.keys(fields).length ? renamed(original, number, fields) : original;
    const id = first(row, "id");
    if (typeof id !== "string" || !id) throw new Error(`${at} needs a text id`);
    if (rows.has(id)) throw new Error(`${at} repeats an id`);
    const abstain = Object.hasOwn(row, "abstain") ? row.abstain : false;
    const group = first(row, "group", "kind");
    if (typeof abstain !== "boolean" || !(group === null || typeof group === "string"))
      throw new Error(`${at}: abstain is true or false, group is text`);
    let expected = first(row, "relevant", "expected", "evidence");
    if (abstain && expected === null) expected = [];
    if (typeof expected === "string" || Number.isInteger(expected)) expected = [expected];
    if (expected !== null) expected = [...new Set(ids(expected, `${at}: relevant`))].sort(byCodePoint);
    if (abstain && expected.length) throw new Error(`${at}: a question to abstain on has no expected source`);
    const retrieved = ids(first(row, "retrieved", "ranked"), `${at}: retrieved`, true);
    rows.set(id, { expected, retrieved, abstain, group });
  }
  if (!rows.size) throw new Error("no questions found");
  return rows;
}

const read = async (path) => new TextDecoder("utf-8", { fatal: true }).decode(await readFile(path));

/** Read a file of either kind. */
export async function load(path, fields) {
  return parse(await read(path), fields);
}

// Four decimals, as Python's round(): an exact tie goes to the even digit. Only odd multiples of 1/32 can tie.
function round(value) {
  if (Math.abs(value * 32) % 2 !== 1) return Number(value.toFixed(4));
  const low = Math.floor(value * 1e4);
  return (low % 2 ? low + 1 : low) / 1e4;
}

const same = (a, b) => a.length === b.length && a.every((item, i) => item === b[i]);

/** Compare what each run found in its first k results, question by question. */
export function compare(before, after, k) {
  if (!Number.isInteger(k) || k < 1) throw new Error("k must be an integer of at least 1");
  if (before.size !== after.size || [...before.keys()].some((id) => !after.has(id))) {
    const onlyFirst = [...before.keys()].filter((id) => !after.has(id));
    const onlySecond = [...after.keys()].filter((id) => !before.has(id));
    const side = (only, label) =>
      `${only.length} only in the ${label}${only.length ? ` (such as ${JSON.stringify(only[0])})` : ""}`;
    throw new Error(
      `the two runs do not hold the same questions: ${side(onlyFirst, "first")}, ${side(onlySecond, "second")}. Use --common to compare the ones they share`,
    );
  }
  let [scored, abstentions, unlabeled] = [0, 0, 0];
  const totals = [0, 0];
  const changed = Object.fromEntries(KINDS.map((kind) => [kind, []]));
  const moves = [];
  const groups = new Map();
  for (const [id, { expected: named, retrieved: old, abstain, group }] of before) {
    const next = after.get(id);
    // Expected sources may be written in one run only.
    if ((named && next.expected && !same(named, next.expected)) || next.abstain !== abstain || next.group !== group)
      throw new Error("the expected sources or labels changed between the two runs");
    if (abstain) abstentions++;
    const expected = named ?? next.expected;
    const runs = [old, next.retrieved];
    const tops = runs.map((run) => new Set(run.slice(0, k).filter((source) => source !== null)));
    if (expected === null) {
      unlabeled++;
      const gone = [...tops[0]].filter((source) => !tops[1].has(source));
      const came = [...tops[1]].filter((source) => !tops[0].has(source));
      if (gone.length || came.length) moves.push({ id, group, gone, new: came });
      continue;
    }
    const item = { id, group, lost: [], found: [], lower: [] };
    let kind = null;
    if (abstain) {
      const quiet = tops.map((top) => !top.size);
      if (quiet[0] !== quiet[1]) kind = quiet[0] ? "worse" : "better";
      item.abstain = true;
    } else if (expected.length) {
      const [had, has] = tops;
      const count = (top) => expected.filter((source) => top.has(source)).length;
      scored++;
      totals[0] += count(had) / expected.length;
      totals[1] += count(has) / expected.length;
      const rank = (run, source) => run.indexOf(source) + 1 || null;
      for (const source of expected) {
        const move = { source, before: rank(old, source), after: rank(next.retrieved, source) };
        if (had.has(source) && !has.has(source)) item.lost.push(move);
        else if (!had.has(source) && has.has(source)) item.found.push(move);
        else if (had.has(source) && move.after > move.before) item.lower.push(move);
      }
      if (item.lost.length) kind = item.found.length ? "mixed" : "worse";
      else kind = item.found.length ? "better" : item.lower.length ? "lower" : null;
    } else continue;
    if (group !== null) {
      if (!groups.has(group)) groups.set(group, { questions: 0, worse: 0, better: 0, mixed: 0, lower: 0 });
      const counts = groups.get(group);
      counts.questions++;
      if (kind) counts[kind]++;
    }
    if (kind) changed[kind].push(item);
  }
  if (!scored && !abstentions && !unlabeled) throw new Error("no question names an expected source");
  return {
    k,
    scored,
    abstentions,
    unlabeled,
    skipped: before.size - scored - abstentions - unlabeled,
    recall_before: scored ? round(totals[0] / scored) : null,
    recall_after: scored ? round(totals[1] / scored) : null,
    ...changed,
    changed: moves,
    groups: Object.fromEntries(groups),
  };
}

/** Keep the questions that every run holds, and say which ones are new or gone. */
export function shared(before, after) {
  const all = [...before, ...after];
  const both = [...before[0].keys()].filter((id) => all.every((run) => run.has(id)));
  if (!both.length) throw new Error("the runs share no question");
  const keep = (runs) => runs.map((run) => new Map(both.map((id) => [id, run.get(id)])));
  const rest = (runs) =>
    [...new Set(runs.flatMap((run) => [...run.keys()]))].filter((id) => !both.includes(id)).sort(byCodePoint);
  return [keep(before), keep(after), { new: rest(after), gone: rest(before) }];
}

const intersection = (sets) => new Set([...sets[0]].filter((item) => sets.every((set) => set.has(item))));
// How likely this mix of hits and misses is when the hit rate is unknown (Jeffreys prior).
const chance = (hits, runs) => {
  let value = 1;
  for (let i = 0; i < runs; i++) value *= ((i < hits ? i : i - hits) + 0.5) / (i + 1);
  return value;
};
// Found clearly less often: always before and never after, or two different rates explain the
// counts at least 10 times better than one shared rate.
const fell = ([old, runsOld], [now, runsNow]) =>
  (old === runsOld && !now) ||
  (now * runsOld < old * runsNow &&
    chance(old, runsOld) * chance(now, runsNow) >= 10 * chance(old + now, runsOld + runsNow));
const minus = (set, others) => [...set].filter((item) => !others.some((other) => other.has(item))).sort(byCodePoint);

/**
 * Compare several runs of each version, for a search that does not always return the same.
 *
 * A source is lost when the runs after have it in the first k clearly less often, and found the other way round.
 * Questions that differ without a clear change go in `unstable` and are not counted as worse. The ones found
 * less often are also in `weaker`: more runs can tell whether they really fell.
 */
export function compareRuns(before, after, k) {
  const runs = [...before, ...after];
  if (before.length === 1 && after.length === 1) return compare(...runs, k);
  if (!before.length || !after.length) throw new Error("name at least one run of each version");
  const pairs = runs.map((run) => compare(before[0], run, k)); // Also checks that every run holds the same questions.
  const changed = Object.fromEntries(KINDS.map((kind) => [kind, []]));
  const [moves, unstable, weaker, groups] = [[], [], [], new Map()];
  for (const [id, { abstain, group }] of before[0]) {
    const labels = runs.map((run) => run.get(id).expected).filter((named) => named !== null);
    const expected = labels[0] ?? null;
    if (labels.some((named) => !same(named, expected)))
      throw new Error("the expected sources or labels changed between the runs");
    const tops = runs.map((run) => {
      const top = run.get(id).retrieved.slice(0, k).filter((source) => source !== null);
      if (abstain) return new Set(top.length ? [] : ["quiet"]);
      return new Set(expected ? expected.filter((source) => top.includes(source)) : top);
    });
    const [old, next] = [tops.slice(0, before.length), tops.slice(before.length)];
    const sources = [...new Set(tops.flatMap((top) => [...top]))].sort(byCodePoint);
    const seen = new Map(
      sources.map((source) => [source, [old, next].map((side) => [side.filter((top) => top.has(source)).length, side.length])]),
    );
    const [gone, came] =
      expected === null
        ? [minus(intersection(old), next), minus(intersection(next), old)]
        : [sources.filter((s) => fell(...seen.get(s))), sources.filter((s) => fell(...seen.get(s).toReversed()))];
    const differ = tops.some((top) => top.size !== tops[0].size || [...top].some((source) => !tops[0].has(source)));
    if (!gone.length && !came.length && differ) {
      unstable.push(id);
      const less = sources.filter((s) => seen.get(s)[0][0] * next.length > seen.get(s)[1][0] * old.length);
      if (less.length && expected !== null)
        weaker.push({ id, runs: Object.fromEntries(less.map((s) => [s, seen.get(s)])) });
    }
    if (expected === null) {
      if (gone.length || came.length) moves.push({ id, group, gone, new: came });
      continue;
    }
    if (!abstain && !expected.length) continue;
    const kind = gone.length ? (came.length ? "mixed" : "worse") : came.length ? "better" : null;
    if (group !== null) {
      if (!groups.has(group)) groups.set(group, { questions: 0, worse: 0, better: 0, mixed: 0, lower: 0 });
      const counts = groups.get(group);
      counts.questions++;
      if (kind) counts[kind]++;
    }
    if (!kind) continue;
    const move = (source) => {
      const [was, is] = [before[0], after[0]].map((run) => run.get(id).retrieved.indexOf(source) + 1 || null);
      return { source, before: was, after: is, runs: seen.get(source) };
    };
    changed[kind].push({
      id,
      group,
      lost: abstain ? [] : gone.map(move),
      found: abstain ? [] : came.map(move),
      lower: [],
      ...(abstain && { abstain: true }),
    });
  }
  const mean = (part) =>
    part[0].recall_after === null ? null : round(part.reduce((sum, pair) => sum + pair.recall_after, 0) / part.length);
  return {
    ...pairs[0],
    recall_before: mean(pairs.slice(0, before.length)),
    recall_after: mean(pairs.slice(before.length)),
    ...changed,
    changed: moves,
    groups: Object.fromEntries(groups),
    runs: [before.length, after.length],
    unstable,
    weaker,
  };
}

// Two made-up questions: one source falls out of the first two results, another one comes in.
const demo = (refund, invoice) =>
  new Map([
    ["refund window?", { expected: ["returns-v2"], retrieved: refund, abstain: false, group: null }],
    ["download an invoice?", { expected: ["billing"], retrieved: invoice, abstain: false, group: null }],
  ]);
const NEXT = "Two made-up questions. Your own: npx memora-checks before.jsonl after.jsonl --k 5\n" +
  "Docs, examples and source: https://github.com/danielfullsite/memora-checks";
const DEMO = [
  demo(["returns-v2", "faq"], ["faq", "terms", "billing"]),
  demo(["returns-v1", "faq", "returns-v2"], ["billing", "faq"]),
];

/** The report the command prints. */
const recall = (value) => (Number.isInteger(value) ? value.toFixed(1) : String(value));

export function text(result) {
  const lines = [];
  const where = (rank) => (rank ? `rank ${rank}` : "not returned");
  if (result.runs)
    lines.push(`${result.runs[0]} runs before, ${result.runs[1]} after: lost means found clearly less often after`);
  if (result.scored)
    lines.push(
      `recall@${result.k}: ${recall(result.recall_before)} before, ${recall(result.recall_after)} after (${result.scored} questions)`,
    );
  if (result.scored || result.abstentions) lines.push(KINDS.map((kind) => `${result[kind].length} ${kind}`).join(", "));
  for (const kind of ["worse", "mixed", "lower"])
    for (const item of result[kind]) {
      const label = `  ${kind.toUpperCase()} ${item.id}:`;
      if (item.abstain) lines.push(`${label} should abstain, now returns a source`);
      for (const move of item[kind === "lower" ? "lower" : "lost"])
        lines.push(
          move.source === HIT
            ? `${label} ${move.runs ? `a hit ${times(move.runs)}` : "a hit before, a miss now"}`
            : `${label} ${kind === "lower" ? "still found" : "lost"} ${move.source} (${move.runs ? times(move.runs) : `${where(move.before)} -> ${where(move.after)}`})`,
        );
    }
  if (result.unlabeled) {
    lines.push(
      `${result.changed.length} of ${result.unlabeled} questions without expected sources changed their first ${result.k} results`,
    );
    for (const { id, gone, new: came } of result.changed)
      lines.push(`  CHANGED ${id}: gone ${gone.join(", ") || "nothing"}; new ${came.join(", ") || "nothing"}`);
  }
  for (const [key, said] of [
    ["unstable", "differ between runs of the same version, not counted as worse"],
    ["new", "only after, not compared"],
    ["gone", "only before, not compared"],
  ])
    if (result[key]?.length) {
      const names = result[key].slice(0, 10).join(", ") + (result[key].length > 10 ? ", ..." : "");
      lines.push(`${result[key].length} ${said}: ${names}`);
    }
  if (result.weaker?.length) {
    lines.push(`${result.weaker.length} of those found less often, not proven. Record more runs of these questions:`);
    for (const { id, runs } of result.weaker.slice(0, 10))
      // Sorted here because a JavaScript object lists number-like names first.
      for (const source of Object.keys(runs).sort(byCodePoint)) lines.push(`  WEAKER ${id}: ${source} ${times(runs[source])}`);
  }
  for (const name of Object.keys(result.groups).sort(byCodePoint)) {
    const counts = result.groups[name];
    lines.push(`  group ${name}: ${counts.worse + counts.mixed} of ${counts.questions} got worse`);
  }
  return lines.join("\n");
}

function comparisonRows(result, before, after) {
  const changed = new Map();
  for (const kind of KINDS) for (const item of result[kind])
    changed.set(item.id, [kind, item.lost.map(({ source }) => source), item.found.map(({ source }) => source)]);
  for (const item of result.changed) changed.set(item.id, ["", item.gone, item.new]);
  const unstable = new Set(result.unstable);
  const rows = [["question", "status", "lost_ids", "gained_ids", "rank_before", "rank_after"]];
  const runs = [...before, ...after];
  for (const [id, { abstain }] of before[0]) {
    const targets = new Set(runs.map((run) => run.get(id).expected).find((value) => value != null));
    const [status, lost, gained] = changed.get(id) ?? [(targets.size || abstain) && !unstable.has(id) ? "same" : "", [], []];
    const ranks = [before, after].map((side) => {
      const first = new Set(side.map((run) => run.get(id).retrieved.findIndex((s) => targets.has(s)) + 1));
      return first.size === 1 ? [...first][0] || "" : "";
    });
    rows.push([id, status, JSON.stringify(lost), JSON.stringify(gained), ...ranks]);
  }
  return rows;
}

function csvReport(result, before, after) {
  return csvRows(comparisonRows(result, before, after));
}

function markdownTable(rows) {
  const cell = (value) => String(value).replaceAll("\\", "\\\\").replaceAll("|", "\\|").replace(/\r\n|[\r\n]/g, " ");
  const line = (row) => "| " + row.map(cell).join(" | ") + " |";
  return [line(rows[0]), line(rows[0].map(() => "---")), ...rows.slice(1).map(line)].join("\n");
}

function markdownReport(result, before, after) {
  const summary = [];
  if (result.scored)
    summary.push(`recall@${result.k}: ${recall(result.recall_before)} before, ${recall(result.recall_after)} after (${result.scored} questions)`);
  if (result.scored || result.abstentions) summary.push(KINDS.map((kind) => `${result[kind].length} ${kind}`).join(", "));
  const rows = comparisonRows(result, before, after);
  rows[0] = ["question", "status", "lost", "gained", "rank before", "rank after"];
  return [...(summary.length ? [summary.join("; "), ""] : []), markdownTable(rows)].join("\n");
}

function csvRows(rows) {
  return rows.map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(",")).join("\n");
}

export const usage = `Usage: memora-checks BEFORE AFTER --k N [options]
       memora-checks BEFORE --against CANDIDATE [CANDIDATE ...] --k N [options]
       memora-checks --baseline-from-git REF CANDIDATE --k N [options]
       memora-checks --demo

BEFORE and AFTER are files, or folders with several runs of the same version.

  --k N             How many results reach your model
  --baseline-from-git REF  Compare the one positional file against itself as it was at this git ref
  --fields NAMES    Names in your own file: rows=results,id=query_id,relevant=gold,retrieved=ids
  --same NAMES      Refuse to compare if these differ between runs: index,model
  --labels NAMES    Comma-separated names for --against candidates
  --common          Compare the questions both sides hold and list the rest
  --max-lost N      Questions allowed to get worse (default 0)
  --report-only     Exit 0 whatever got worse
  --github-summary  Also write the report to the job summary
  --format FORMAT   Write text (default), CSV, HTML, or Markdown
  --output PATH     Write the report to a file (required for HTML)
  --json            Print the full comparison as JSON
  --demo            Show the output on two made-up questions

Exit codes: 0 passed, 1 too many questions got worse, 2 cannot compare.`;

/** One file, or every run in a folder. */
async function files(name) {
  if (!(await stat(name)).isDirectory()) return [name];
  const inside = (await readdir(name)).filter((file) => [".jsonl", ".json"].includes(extname(file))).sort(byCodePoint);
  if (!inside.length) throw new Error(`${name} holds no .jsonl or .json files`);
  return inside.map((file) => join(name, file));
}

function pairs(value) {
  return Object.fromEntries(
    value.split(",").map((pair) => {
      const cut = pair.indexOf("=");
      if (cut < 1 || cut === pair.length - 1)
        throw new Error("write --fields as id=query_id,relevant=gold,retrieved=ids");
      return [pair.slice(0, cut), pair.slice(cut + 1)];
    }),
  );
}

function baselineFromGit(ref, candidate) {
  const path = candidate;
  const env = { ...process.env };
  delete env.GIT_DIR;
  delete env.GIT_WORK_TREE;
  const shown = spawnSync("git", ["show", `${ref}:./${basename(path)}`], {
    cwd: dirname(path),
    env,
    encoding: "buffer",
    // Without this, Node gives up on files over 1 MB.
    maxBuffer: Infinity,
  });
  if (shown.error?.code === "ENOENT") throw new Error("git is not installed, or the folder of the file does not exist");
  if (shown.status !== 0)
    throw new Error(new TextDecoder().decode(shown.stderr).trim() || `could not read ${candidate} at ${ref}`);
  const folder = mkdtempSync(join(tmpdir(), "memora-checks-"));
  const baseline = join(folder, basename(path));
  writeFileSync(baseline, shown.stdout);
  process.once("exit", () => rmSync(folder, { recursive: true, force: true }));
  return baseline;
}

/** Refuse to compare runs that say they used different data, index or settings. */
function checkSame(paths, contents, fields, names) {
  const about = contents.map((content) => document(content, fields)[1]);
  for (const name of names) {
    const values = about.map((run) => at(run, name));
    const missing = values.indexOf(null);
    if (missing >= 0) throw new Error(`${paths[missing]} does not say its ${name}`);
    const written = [...new Set(values.map((value) => JSON.stringify(value)))];
    if (written.length > 1) throw new Error(`${name} is not the same in every run: ${written.join(", ")}`);
  }
}

/** Run the command. Returns the exit code. */
async function against(baseline, candidates, fields, k, values) {
  const labels = values.labels
    ? values.labels.split(",")
    : candidates.map((name) => basename(name, extname(basename(name))));
  if (labels.length !== candidates.length || new Set(labels).size !== labels.length)
    throw new Error("--labels needs one distinct name per --against file");

  const basePaths = await files(baseline);
  const baseContents = await Promise.all(basePaths.map(read));
  const base = baseContents.map((content) => parse(content, fields));
  const rows = [];
  const pages = [];
  let everywhere;
  for (const [index, candidate] of candidates.entries()) {
    const paths = await files(candidate);
    const contents = await Promise.all(paths.map(read));
    if (values.same)
      checkSame([...basePaths, ...paths], [...baseContents, ...contents], fields, values.same.split(","));
    let [before, after, extra] = [base, contents.map((content) => parse(content, fields)), {}];
    if (values.common) [before, after, extra] = shared(before, after);
    const result = { ...compareRuns(before, after, k), ...extra };
    rows.push({ label: labels[index], ...result });
    pages.push({ label: labels[index], result, before, after });
    const ids = new Set([...result.worse, ...result.mixed].map(({ id }) => id));
    everywhere = everywhere ? new Set([...everywhere].filter((id) => ids.has(id))) : ids;
  }

  const width = Math.max("candidate".length, ...labels.map((label) => [...label].length));
  const padLabel = (label) => label + " ".repeat(width - [...label].length);
  const lines = [
    `baseline ${baseline}, ${rows.length} candidates, ${rows[0].scored} scored questions`,
    `${padLabel("candidate")}  ${`recall@${k}`.padEnd(18)}  worse  better  mixed  lower`,
  ];
  const counts = (result) => KINDS.map((kind) => result[kind].length);
  for (const result of rows) {
    const change = result.scored ? `${recall(result.recall_before)} to ${recall(result.recall_after)}` : "-";
    const columns = counts(result).map((count, index) => String(count).padStart(index === 1 ? 6 : 5));
    lines.push(`${padLabel(result.label)}  ${change.padEnd(18)}  ${columns.join("  ")}`);
  }
  if (everywhere.size) {
    const ids = [...everywhere].sort(byCodePoint);
    lines.push(`worse in every candidate: ${ids.length}: ${ids.slice(0, 10).join(", ")}${ids.length > 10 ? ", ..." : ""}`);
  }
  for (const result of rows) {
    const bad = text(result).split("\n").filter((line) => /^  (WORSE|MIXED)/.test(line));
    if (bad.length) lines.push(`${result.label}:`, ...bad);
  }

  const plain = lines.join("\n");
  if (values["github-summary"]) {
    if (!process.env.GITHUB_STEP_SUMMARY) throw new Error("--github-summary needs GITHUB_STEP_SUMMARY");
    await appendFile(process.env.GITHUB_STEP_SUMMARY, `## Candidates against ${baseline}\n\n\`\`\`\`text\n${plain}\n\`\`\`\`\n`);
  }
  const csvRecall = (value) => value === null ? "" : recall(value);
  let rendered;
  if (values.json) rendered = JSON.stringify({ k, baseline, candidates: rows });
  else if (values.format === "csv") {
    rendered = csvRows([
      ["candidate", "recall_before", "recall_after", ...KINDS],
      ...rows.map((r) => [r.label, csvRecall(r.recall_before), csvRecall(r.recall_after), ...counts(r)]),
    ]);
  } else if (values.format === "markdown") {
    rendered = [lines[0], "", markdownTable([
      ["candidate", "recall before", "recall after", ...KINDS],
      ...rows.map((r) => [r.label, csvRecall(r.recall_before), csvRecall(r.recall_after), ...counts(r)]),
    ])].join("\n");
  } else if (values.format === "html") {
    const pyValue = (value) => value === null ? "None" : recall(value);
    const table = rows.map((r) => `<tr><td>${escape(r.label)}</td><td class=n>${pyValue(r.recall_before)}</td><td class=n>${pyValue(r.recall_after)}</td>` +
      KINDS.map((kind) => `<td class=n>${r[kind].length}</td>`).join("") + "</tr>").join("");
    const bodies = pages.map(({ label, result, before, after }) => {
      const page = htmlReport(result, before, after, `${baseline} vs ${label}`);
      return page.split("<body>")[1].split("</body>")[0];
    });
    rendered = `<!doctype html><html lang=en><meta charset=utf-8><title>${escape(baseline)}: ${rows.length} candidates</title>` +
      `<style>${style}</style><body><h1>${escape(baseline)} against ${rows.length} candidates</h1>` +
      `<table><tr><th>candidate</th><th>recall@${k} before</th><th>after</th><th>worse</th><th>better</th><th>mixed</th>` +
      `<th>lower</th></tr>${table}</table>` + bodies.map((body) => `<hr>${body}`).join("") + "</body></html>";
  } else rendered = plain;
  if (values.output) await writeFile(values.output, rendered + "\n", "utf8");
  else console.log(rendered);
  return !values["report-only"] && rows.some((r) => r.worse.length + r.mixed.length > Number(values["max-lost"])) ? 1 : 0;
}

export async function main(argv) {
  try {
    const { positionals, values, tokens } = parseArgs({
      args: argv,
      allowPositionals: true,
      tokens: true,
      options: {
        k: { type: "string" },
        "baseline-from-git": { type: "string" },
        against: { type: "boolean" },
        labels: { type: "string" },
        fields: { type: "string" },
        same: { type: "string" },
        common: { type: "boolean" },
        "max-lost": { type: "string", default: "0" },
        "report-only": { type: "boolean" },
        "github-summary": { type: "boolean" },
        demo: { type: "boolean" },
        json: { type: "boolean" },
        format: { type: "string", default: "text" },
        output: { type: "string" },
        help: { type: "boolean", short: "h" },
      },
    });
    if (values.help) {
      console.log(usage);
      return 0;
    }
    if (!["text", "csv", "html", "markdown"].includes(values.format)) throw new Error("--format must be text, csv, html or markdown");
    if (values.json && values.format !== "text")
      throw new Error(`choose --json or --format ${values.format}, not both`);
    if (values.format === "html" && !values.output) throw new Error("--format html needs --output report.html");
    const emit = async (result, before, after, plain) => {
      let rendered = plain;
      if (values.format === "csv") rendered = csvReport(result, before, after);
      if (values.format === "markdown") rendered = markdownReport(result, before, after);
      if (values.format === "html") rendered = htmlReport(result, before, after);
      if (values.output) await writeFile(values.output, rendered + "\n", "utf8");
      else console.log(rendered);
    };
    if (values.demo) {
      const result = compare(...DEMO, 2);
      await emit(result, [DEMO[0]], [DEMO[1]], values.json ? JSON.stringify(result) : text(result));
      if (values.format === "text" && !values.json) console.error(NEXT);
      return 0;
    }
    const fields = values.fields ? pairs(values.fields) : {};
    const k = values.k ?? (fields.hit ? "1" : undefined);
    if (values["baseline-from-git"]) {
      if (positionals.length !== 1 || values.against)
        throw new Error("--baseline-from-git takes exactly one file and no --against");
      const candidate = positionals[0];
      positionals.unshift(baselineFromGit(values["baseline-from-git"], candidate));
    }
    if (positionals.length < 2 || (!values.against && positionals.length !== 2) || k === undefined) throw new Error("name the two files and --k, or use --demo");
    if (!/^\d+$/.test(k) || !Number(k) || !/^\d+$/.test(values["max-lost"]))
      throw new Error("--k must be at least 1 and --max-lost at least 0");
    if (values.against) {
      const marker = tokens.findIndex((token) => token.kind === "option" && token.name === "against");
      if (tokens.slice(0, marker).filter((token) => token.kind === "positional").length !== 1)
        throw new Error("name one baseline before --against and the candidates after it");
      return await against(positionals[0], positionals.slice(1), fields, Number(k), values);
    }
    if (values.labels !== undefined) throw new Error("--labels requires --against");
    const sides = [await files(positionals[0]), await files(positionals[1])];
    const paths = sides.flat();
    const contents = await Promise.all(paths.map(read));
    if (values.same) checkSame(paths, contents, fields, values.same.split(","));
    const runs = contents.map((content) => parse(content, fields));
    let [before, after, extra] = [runs.slice(0, sides[0].length), runs.slice(sides[0].length), {}];
    if (values.common) [before, after, extra] = shared(before, after);
    const result = { ...compareRuns(before, after, Number(k)), ...extra };
    const report = fields.hit ? text(result).replace(`recall@${k}:`, "hit rate:") : text(result);
    if (values["github-summary"]) {
      if (!process.env.GITHUB_STEP_SUMMARY) throw new Error("--github-summary needs GITHUB_STEP_SUMMARY");
      const markdown = `## Questions that got worse\n\n\`\`\`\`text\n${report}\n\`\`\`\`\n`;
      await appendFile(process.env.GITHUB_STEP_SUMMARY, markdown);
    }
    await emit(result, before, after, values.json ? JSON.stringify(result) : report);
    if (values["report-only"]) return 0;
    return result.worse.length + result.mixed.length > Number(values["max-lost"]) ? 1 : 0;
  } catch (error) {
    console.error(`Cannot compare: ${error.message}`);
    return 2;
  }
}
