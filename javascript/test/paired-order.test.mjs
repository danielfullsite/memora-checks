import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const CLI = resolve(HERE, "..", "cli", "check.js");

test("swapped question order names first differing index and both questions", () => {
  const dir = mkdtempSync(join(tmpdir(), "memora-order-"));
  try {
    const baseline = join(dir, "baseline.json");
    const candidate = join(dir, "candidate.json");
    const rows = [
      { question: "q1", expected: "n1", actual: "n1" },
      { question: "q2", expected: "n2", actual: "n2" },
      { question: "q3", expected: "n3", actual: "n3" },
    ];
    writeFileSync(baseline, JSON.stringify(rows), "utf8");
    writeFileSync(candidate, JSON.stringify([rows[0], rows[2], rows[1]]), "utf8");

    const res = spawnSync(
      process.execPath,
      [CLI, baseline, candidate, "--no-telemetry"],
      { encoding: "utf8" },
    );
    assert.equal(res.status, 2);
    assert.match(res.stderr, /index 1/);
    assert.match(res.stderr, /q2/);
    assert.match(res.stderr, /q3/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
