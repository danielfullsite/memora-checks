// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import test from "node:test";
import { check, pgvectorToCases } from "memora-checks";

test("pgvector accepts array and mapping rows in query order", () => {
  const rows = [
    [[7, 0.1], [8, 0.2]],
    [{ distance: 0.1, id: " returns " }, { id: "shipping" }],
    [],
    [[0, 0.2]],
  ];
  assert.deepEqual(
    pgvectorToCases(rows, ["8", "returns", null, 0], {
      questions: [" First ", "Second", "Third", "Fourth"],
    }),
    [
      { question: "First", expected: "8", actual: "7" },
      { question: "Second", expected: "returns", actual: "returns" },
      { question: "Third", expected: null, actual: null },
      { question: "Fourth", expected: "0", actual: "0" },
    ],
  );
});

test("pgvector reads only the first result row", () => {
  const cases = pgvectorToCases(
    [[["first", 0.1], null], [{ id: "second" }, {}]],
    ["first", "second"],
    { questions: ["First", "Second"] },
  );
  assert.deepEqual(cases.map(({ actual }) => actual), ["first", "second"]);
  assert.equal(check(cases, cases).passed, true);
});

test("pgvector rejects malformed result lists and first rows", () => {
  const options = { questions: ["First"] };
  assert.throws(() => pgvectorToCases({}, ["a"], options), /list of pgvector results/);
  for (const result of [null, {}, "a"]) {
    assert.throws(() => pgvectorToCases([result], ["a"], options), /list of pgvector rows/);
  }
  for (const first of [null, [], "a", 7]) {
    assert.throws(() => pgvectorToCases([[first]], ["a"], options), /first pgvector row/);
  }
  for (const first of [[null, 0.1], [undefined], { distance: 0.1 }, { id: null }, { id: undefined }]) {
    assert.throws(() => pgvectorToCases([[first]], ["a"], options), /first pgvector row needs an ID/);
  }
  for (const id of ["", " ", true, 1.5, Number.MAX_SAFE_INTEGER + 1, {}]) {
    assert.throws(() => pgvectorToCases([[{ id }]], ["a"], options), /nonempty text ID/);
  }
});

test("pgvector requires an expected ID and unique question per query", () => {
  const rows = [[{ id: "a" }], []];
  assert.throws(() => pgvectorToCases(rows, ["a"], { questions: ["First", "Second"] }), /Provide one expected ID/);
  assert.throws(() => pgvectorToCases(rows, ["a", null]), /Provide one question/);
  assert.throws(() => pgvectorToCases(rows, ["a", null], { questions: null }), /Provide one question/);
  assert.throws(() => pgvectorToCases(rows, ["a", null], { questions: ["First"] }), /Provide one question/);
  assert.throws(() => pgvectorToCases(rows, ["a", null], { questions: ["First", " "] }), /Every case needs a question/);
  assert.throws(() => pgvectorToCases(rows, ["a", null], { questions: ["First", " First "] }), /Duplicate question/);
  const before = pgvectorToCases(rows, ["a", null], { questions: ["First", "Second"] });
  const after = pgvectorToCases(rows, ["a", null], { questions: ["Second", "First"] });
  assert.throws(() => check(before, after), /Question order differs/);
});
