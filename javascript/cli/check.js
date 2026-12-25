#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
import { appendFile, readFile, stat } from "node:fs/promises";
import { measure } from "./measurement.js";
import { parseArgs } from "node:util";
import { parseCases } from "../src/evaluate.js";
import { check, summarize, integrity } from "../src/checks.js";
import * as ranked from "../src/ranked.js";

const help = `Memora Checks · compare paired retrieval results

Usage: memora-check BASELINE CANDIDATE [options]
       memora-check --integrity file.json
       memora-checks BEFORE.jsonl AFTER.jsonl --k N   Ranked results: name each question that lost its source
       memora-checks --demo                           Show that output on two made-up questions

  BASELINE CANDIDATE    Ordered UTF-8 CSV or JSON files with question, expected and actual
  --max-regressions N   Maximum newly incorrect cases (integer 0–100000, default 0)
  --min-accuracy PCT    Minimum candidate accuracy (integer 0–100, default 0)
  --no-telemetry        Disable CLI metrics (off in 0.1.9). MEMORA_TELEMETRY=0 also works.
  --json                Print only an aggregate JSON summary
  --github-summary      Append aggregate Markdown to GITHUB_STEP_SUMMARY
  -h, --help            Show this help

Exit codes: 0 passed, 1 failed a threshold, 2 invalid arguments, input or output.`;

function option(name, values) {
  const list = values[name];
  if (list === undefined) return 0;
  if (list.length !== 1 || !/^\d+$/.test(list[0]))
    throw Error(`Supply --${name} once with a nonnegative integer.`);
  return Number(list[0]);
}

async function load(file, label) {
  let info, raw;
  try {
    info = await stat(file);
    if (!info.isFile() || info.size > 64 * 1024 * 1024) throw Error();
    raw = new TextDecoder("utf-8", { fatal: true }).decode(
      await readFile(file),
    );
  } catch {
    throw Error(`${label} must be a readable UTF-8 file up to 64 MiB.`);
  }
  return { info, rows: parseCases(raw, file) };
}

function checkQuestionOrder(baseline, candidate) {
  if (!Array.isArray(baseline.rows) || !Array.isArray(candidate.rows) || baseline.rows.length !== candidate.rows.length) return;
  for (let index = 0; index < baseline.rows.length; index++) {
    const a = baseline.rows[index];
    const b = candidate.rows[index];
    if (!a || typeof a !== "object" || !b || typeof b !== "object") return;
    if (typeof a.question !== "string" || typeof b.question !== "string") return;
    const qa = a.question.trim();
    const qb = b.question.trim();
    if (qa !== qb)
      throw Error(`Index ${index}: baseline question "${qa}" does not match candidate question "${qb}". Use the same question order in both files.`);
  }
}

function display(s, markdown = false) {
  const rate = (hits, total) =>
    total ? `${hits}/${total} (${((100 * hits) / total).toFixed(2)}%)` : "N/A";
  const lines = [
    ["Metric", "Baseline", "Candidate"],
    [
      "Accuracy",
      ...[s.baseline, s.candidate].map((r) => rate(r.correct, s.total)),
    ],
    [
      "Top-1 retrieval",
      ...[s.baseline, s.candidate].map((r) => rate(r.hits, r.answerable)),
    ],
    [
      "Abstention",
      ...[s.baseline, s.candidate].map((r) =>
        rate(r.rejected, s.total - r.answerable),
      ),
    ],
  ];
  const table = markdown
    ? lines.map((r) => "| " + r.join(" | ") + " |")
    : lines.map(([label, a, b]) => label.padEnd(18) + a.padEnd(28) + b);
  if (markdown) table.splice(1, 0, "| --- | ---: | ---: |");
  return [
    (markdown ? "## " : "") + "Memora Checks · " + (s.passed ? "PASS" : "FAIL"),
    "",
    ...table,
    "",
    `${s.fixes} fixes · ${s.regressions} regressions · ${s.unchanged} unchanged`,
    "",
    `Maximum regressions ${s.maxRegressions} · Minimum accuracy ${s.minAccuracy}%`,
  ].join("\n");
}

// Match the browser's shareCheck.js fragment without adding a dependency to
// the offline CLI. Only counts and thresholds can enter the optional link.
function reportLink(s) {
  const fragment = [
    s.total,
    s.baseline.correct,
    s.candidate.correct,
    s.fixes,
    s.regressions,
    s.maxRegressions,
    s.minAccuracy,
  ].join("-");
  return `[Review counts in Memora](https://memora.services/report#${fragment}) · Editable counts and thresholds only. CLI telemetry is off in 0.1.9.`;
}

async function appendSummary(summary, inputs) {
  const path = process.env.GITHUB_STEP_SUMMARY;
  if (!path) throw Error("--github-summary requires GITHUB_STEP_SUMMARY.");
  try {
    const file = await stat(path).catch((err) => {
      if (err.code !== "ENOENT") throw err;
    });
    if (
      file &&
      (!file.isFile() ||
        inputs.some(
          ({ info }) => file.dev === info.dev && file.ino === info.ino,
        ))
    )
      throw Error();
    await appendFile(
      path,
      `\n${display(summary, true)}\n\n${reportLink(summary)}\n\n`,
    );
  } catch {
    throw Error(
      "Cannot append to GITHUB_STEP_SUMMARY. Use a writable file separate from both inputs.",
    );
  }
}

async function main() {
  // --k, --demo and --fields belong to the comparison of ranked results, which names each question that broke.
  const argv = process.argv.slice(2);
  if (argv.some((arg) => ["--k", "--demo", "--fields"].includes(arg.split("=")[0])))
    return ranked.main(argv.filter((arg) => arg !== "--no-telemetry"));
  let args;
  try {
    args = parseArgs({
      allowPositionals: true,
      options: {
        integrity: { type: "boolean" },
        "no-telemetry": { type: "boolean" },
        help: { type: "boolean", short: "h" },
        "max-regressions": { type: "string", multiple: true },
        "min-accuracy": { type: "string", multiple: true },
        json: { type: "boolean" },
        "github-summary": { type: "boolean" },
      },
    });
  } catch {
    throw Error("Invalid arguments. See --help.");
  }
  const { positionals, values } = args;
  if (values.help) {
    console.log(help);
    return 0;
  }
  if (!values["no-telemetry"] && process.env.MEMORA_TELEMETRY !== "0") console.error("Memora Checks 0.1.9 · CLI telemetry is off. No check data is sent. Opt out: --no-telemetry or MEMORA_TELEMETRY=0. https://memora.services/privacy#check-usage");
  const metrics = {
    source: "cli_js",
    version: "0.1.9",
    off: values["no-telemetry"],
  };
  if (values.integrity) {
    if (
      positionals.length !== 1 ||
      values["max-regressions"] ||
      values["min-accuracy"] ||
      values["github-summary"]
    )
      throw Error("Use --integrity with one input file.");
    let input;
    try {
      const info = await stat(positionals[0]);
      if (info.isFile() && info.size <= 64 * 1024 * 1024)
        input = JSON.parse(await readFile(positionals[0], "utf8"));
    } catch {}
    const report = integrity(input);
    const code = { PASS: 0, BLOCK: 1, HOLD: 2 }[report.decision];
    console.log(JSON.stringify(report));
    await measure({
      ...metrics,
      code,
      total: report.rows.length,
      inputs: [input, input?.cases],
    });
    return code;
  }
  if (positionals.length !== 2)
    throw Error("Specify BASELINE and CANDIDATE. See --help.");
  if (positionals[0].endsWith(".jsonl"))
    throw Error("For ranked results in JSON Lines, add --k.");
  const options = {
    maxRegressions: option("max-regressions", values),
    minAccuracy: option("min-accuracy", values),
  };
  const baseline = await load(positionals[0], "Baseline");
  const candidate = await load(positionals[1], "Candidate");
  checkQuestionOrder(baseline, candidate);
  const summary = summarize(check(baseline.rows, candidate.rows, options));
  if (values["github-summary"])
    await appendSummary(summary, [baseline, candidate]);
  console.log(values.json ? JSON.stringify(summary) : display(summary));
  const code = summary.passed ? 0 : 1;
  await measure({
    ...metrics,
    code,
    total: summary.total,
    inputs: [baseline.rows, candidate.rows],
  });
  return code;
}

try {
  process.exitCode = await main();
} catch (err) {
  console.error("Memora Checks · " + err.message);
  process.exitCode = 2;
}
