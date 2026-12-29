// node --test javascript/test/single-file.test.mjs
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { copyFileSync, mkdtempSync, readFileSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const path = (name) => fileURLToPath(new URL(`../../${name}`, import.meta.url));
const cli = path("javascript/cli/check.js");
const committed = path("examples/ranked/ranked_diff.mjs");
const dir = mkdtempSync(join(tmpdir(), "memora-single-"));
test.after(() => rmSync(dir, { recursive: true, force: true }));
const copy = join(dir, "ranked_diff.mjs");
copyFileSync(committed, copy);

const node = (...args) => {
  const { status, stdout, stderr } = spawnSync(process.execPath, args, { cwd: dir, encoding: "utf8" });
  return { status, stdout, stderr };
};

test("the committed file is up to date", () => {
  const built = join(dir, "built.mjs");
  assert.equal(node(path("scripts/build-single-file.mjs"), built).status, 0);
  const content = (name) => readFileSync(name, "utf8").replaceAll("\r\n", "\n");
  assert.ok(content(built) === content(committed), "run node scripts/build-single-file.mjs and commit the result");
});

test("a copy runs the demo", () => {
  const result = node(copy, "--demo");
  assert.match(result.stdout, /^recall@/);
  assert.deepEqual(result, node(cli, "--demo"));
});

test("a copy gives the same report as the package in every format", () => {
  const files = ["before", "after"].map((name) => path(`examples/lancedb-upgrade/${name}.jsonl`));
  for (const options of [[], ["--json"], ["--format", "csv"], ["--format", "markdown"]]) {
    const result = node(copy, ...files, "--k", "5", ...options);
    assert.equal(result.status, 1, result.stderr);
    assert.deepEqual(result, node(cli, ...files, "--k", "5", ...options));
  }
  const pages = [copy, cli].map((command, i) => {
    const page = join(dir, `${i}.html`);
    assert.equal(node(command, ...files, "--k", "5", "--format", "html", "--output", page).status, 1);
    return readFileSync(page, "utf8");
  });
  assert.equal(pages[0], pages[1]);
});

test("a wrong command fails", () => {
  assert.equal(node(copy, "missing.jsonl", "missing.jsonl", "--k", "5").status, 2);
});

test("a link to the copy runs too", { skip: process.platform === "win32" }, () => {
  symlinkSync(copy, join(dir, "link.mjs"));
  assert.match(node(join(dir, "link.mjs"), "--demo").stdout, /^recall@/);
});

test("importing the copy does not run the command", () => {
  const script = 'import { record } from "./ranked_diff.mjs"; console.log(typeof record);';
  assert.deepEqual(node("--input-type=module", "-e", script), { status: 0, stdout: "function\n", stderr: "" });
});
