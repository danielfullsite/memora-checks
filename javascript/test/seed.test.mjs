// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { pick, read } from "../src/seed.js";

const cli = fileURLToPath(new URL("../cli/check.js", import.meta.url));
const pythonWorkingDir = fileURLToPath(new URL("../../python/", import.meta.url));
const dir = mkdtempSync(join(tmpdir(), "memora-seed-"));
test.after(() => rmSync(dir, { recursive: true, force: true }));
const file = (name, contents) => {
  const path = join(dir, name);
  writeFileSync(path, contents, "utf8");
  return path;
};

const common = [
  "how do I return an item?", "HOW DO I RETURN AN ITEM!", "how do I return an item.", "how do I return an item",
  "refund window?", "refund window?", "refund window?",
  "how do I cancel my order?", "how do I cancel my order?", "how do I track a parcel?", "how do I track a parcel?",
  "download an invoice", "download an invoice",
];
const personal = [
  "my email is test@example.test", "order 123456789 status", "call me at +1 202 555 0119",
  "https://example.test/?token=example", "my api_key: zzzzzzzzzz", "client_secret: qwertyuiop",
  '{"password":"test-example"}', "Bearer A1b2C3d4E5f6", "ghp_abcdefghijklmnopqrstuv",
  "my IBAN is GB82WEST12345698765432",
];

test("seed folds repeated questions, spreads openings, and fills spare slots", () => {
  const chosen = pick(common, 4);
  assert.deepEqual(chosen.map(({ question }) => question), [
    "how do I return an item?", "refund window?", "how do I cancel my order?", "download an invoice",
  ]);
  assert.equal(chosen[0].asked, 4);
  assert.equal(pick(common, 10).length, 5);
  assert.deepEqual(pick(["Straße plan?", "STRAẞE PLAN!"]), [{ question: "Straße plan?", asked: 2 }]);
  assert.throws(() => pick(common, 0), /at least 1/);
  assert.throws(() => pick(common, 10, 0), /at least 1/);
});

test("seed filters synthetic personal strings before counting", () => {
  assert.deepEqual(pick([...personal, ...personal], 20, 1), []);
  const useful = "how do I reset my password?";
  assert.deepEqual(pick([...personal, useful], 10, 1), [{ question: useful, asked: 1 }]);
  assert.deepEqual(pick([...personal, useful]), []);
});

test("seed reads JSON Lines, JSON lists, CSV, TSV and plain lines", async () => {
  const a = file("queries.jsonl", '\uFEFF{"query":"first one"}\r\n{"msg":"custom field"}\r\n');
  const b = file("queries.json", '{"rows":[{"question":"second one"},"third one"]}');
  const c = file("queries.csv", 'time,prompt\r\n1,"fourth, \"\"quoted\"\""\r\n2,"fifth\r\nline"\r\n3,\r\n');
  const d = file("queries.tsv", "time\tq\n1\tsixth one\n");
  const e = file("queries.txt", "\uFEFFseventh one\r\n\r\neighth one\r\n");
  assert.deepEqual(await read(a), ["first one"]);
  assert.deepEqual(await read(file("custom.jsonl", '{"msg":"custom field"}\n'), "msg"), ["custom field"]);
  await assert.rejects(read(a, "unknown"), /a row has no text/);
  assert.deepEqual(await read(b), ["second one", "third one"]);
  assert.deepEqual(await read(c), ['fourth, "quoted"', "fifth\nline"]);
  assert.deepEqual(await read(d), ["sixth one"]);
  assert.deepEqual(await read(e), ["seventh one", "", "eighth one"]);
});

test("seed detects semicolon CSV from the header and keeps other delimiters", async () => {
  const log = file("log.csv", 'question;user\nHow do I get a refund;1\n"Refund; how long?";2\n');
  assert.deepEqual(await read(log), ["How do I get a refund", "Refund; how long?"]);
  const custom = file("custom.csv", '"user";"msg"\n1;"A, B; or C?"\n');
  assert.deepEqual(await read(custom, "msg"), ["A, B; or C?"]);
  const csv = file("comma.csv", 'question,"user;id"\nRefund; how long?,1\n');
  assert.deepEqual(await read(csv), ["Refund; how long?"]);
  const tab = file("tab.tsv", "question\tuser\nRefund; how long?\t1\n");
  assert.deepEqual(await read(tab), ["Refund; how long?"]);
});

test("seed CLI matches Python and keeps malformed query text out of errors", () => {
  const log = file("seed.jsonl", [...common, ...personal, "is shipping free?"].map((query) => JSON.stringify({ query })).join("\n"));
  const args = ["seed", log, "--count", "4"];
  const js = spawnSync(process.execPath, [cli, ...args], { encoding: "utf8" });
  assert.equal(js.status, 0, js.stderr);
  assert.equal(js.stdout.trimEnd().split("\n").length, 4);
  assert.match(js.stderr, /queries read.*4 picked/);
  assert.doesNotMatch(js.stdout + js.stderr, /example\.test|api_key/);

  const python = process.platform === "win32" ? "python" : "python3";
  const py = spawnSync(python, ["-B", "-m", "memora_checks", ...args], { cwd: pythonWorkingDir, encoding: "utf8" });
  assert.equal(py.status, js.status, py.stderr);
  assert.equal(py.stdout.replaceAll("\r\n", "\n"), js.stdout);
  assert.equal(py.stderr.replaceAll("\r\n", "\n"), js.stderr);

  const output = join(dir, "questions.txt");
  const written = spawnSync(process.execPath, [cli, "seed", log, "--min-asked", "1", "--out", output], { encoding: "utf8" });
  assert.equal(written.status, 0, written.stderr);
  assert.equal(written.stdout, "");
  assert.match(readFileSync(output, "utf8"), /is shipping free\?/);
  assert.match(written.stderr, /memora-checks init --questions/);

  const malformed = file("malformed.jsonl", "password: malformed-private-input");
  const bad = spawnSync(process.execPath, [cli, "seed", malformed], { encoding: "utf8" });
  assert.equal(bad.status, 2);
  assert.match(bad.stderr, /invalid JSON on line 1/);
  assert.doesNotMatch(bad.stderr, /malformed-private-input/);
});
