// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import test from "node:test";
import { check, chromaToCases, llamaindexToCases, qdrantToCases } from "memora-checks";

test("Qdrant accepts point lists and response objects in query order", () => {
  const results = [
    [{ id: "shipping", score: 0.91 }, { id: "returns" }],
    { points: [] },
    { points: [{ id: 7 }] },
  ];
  assert.deepEqual(
    qdrantToCases(results, ["returns", null, "7"], { questions: [" First ", "Second", "Third"] }),
    [
      { question: "First", expected: "returns", actual: "shipping" },
      { question: "Second", expected: null, actual: null },
      { question: "Third", expected: "7", actual: "7" },
    ],
  );
});

test("Chroma reads the first ID from each list and ignores other result fields", () => {
  const result = { ids: [["shipping", "returns"], [], [7]], documents: [["ignored"]] };
  assert.deepEqual(
    chromaToCases(result, ["returns", null, 7], { questions: ["First", "Second", "Third"] }),
    [
      { question: "First", expected: "returns", actual: "shipping" },
      { question: "Second", expected: null, actual: null },
      { question: "Third", expected: "7", actual: "7" },
    ],
  );
});

test("Qdrant rejects malformed points and missing IDs", () => {
  for (const results of [{}, [null], [{}], [["not a point"]], [[{ score: 0.5 }]], [[{ id: undefined }]]]) {
    assert.throws(() => qdrantToCases(results, ["a"], { questions: ["First"] }));
  }
});

test("Chroma rejects missing or flat ID lists", () => {
  for (const result of [{}, { ids: null }, { ids: ["a"] }, { ids: [[undefined]] }]) {
    assert.throws(() => chromaToCases(result, ["a"], { questions: ["First"] }));
  }
});

test("LlamaIndex reads the first node ID and uses null for empty results", () => {
  const results = [
    [{ node: { id_: "shipping", node_id: "legacy" }, score: 0.9 }, { node: { id_: "returns" } }],
    [],
    [{ node: { node_id: "returns" }, score: 0.8 }],
  ];
  assert.deepEqual(
    llamaindexToCases(results, ["returns", null, "returns"], { questions: [" First ", "Second", "Third"] }),
    [
      { question: "First", expected: "returns", actual: "shipping" },
      { question: "Second", expected: null, actual: null },
      { question: "Third", expected: "returns", actual: "returns" },
    ],
  );
});

test("LlamaIndex rejects malformed result lists and missing node IDs", () => {
  const options = { questions: ["First"] };
  assert.throws(() => llamaindexToCases(null, ["a"], options), /list of LlamaIndex results/);
  assert.throws(() => llamaindexToCases([{}], ["a"], options), /list of LlamaIndex hits/);
  for (const hit of [null, {}, { node: {} }, { node: { node_id: null } }]) {
    assert.throws(() => llamaindexToCases([[hit]], ["a"], options), /first LlamaIndex hit needs a node ID/);
  }
  assert.throws(() => llamaindexToCases([[{ node: { id_: "" } }]], ["a"], options), /nonempty text ID/);
});

for (const [name, toCases, input] of [
  ["Qdrant", qdrantToCases, [[{ id: "a" }], []]],
  ["Chroma", chromaToCases, { ids: [["a"], []] }],
  ["LlamaIndex", llamaindexToCases, [[{ node: { id_: "a" } }], []]],
]) {
  test(`${name} requires one expected ID and question per query`, () => {
    assert.throws(() => toCases(input, ["a", null]), /Provide one question/);
    assert.throws(() => toCases(input, ["a", null], { questions: null }), /Provide one question/);
    assert.throws(() => toCases(input, ["a", null], { questions: ["First"] }), /Provide one question/);
    assert.throws(() => toCases(input, ["a"], { questions: ["First", "Second"] }), /Provide one expected ID/);
    assert.throws(() => toCases(input, ["a", null], { questions: ["First", " "] }), /Every case needs a question/);
    assert.throws(() => toCases(input, ["a", null], { questions: ["First", " First "] }), /Duplicate question/);
  });

  test(`${name} retains labels for paired comparison`, () => {
    const before = toCases(input, ["a", null], { questions: ["First", "Second"] });
    const after = toCases(input, ["a", null], { questions: ["Second", "First"] });
    assert.equal(check(before, before).passed, true);
    assert.throws(() => check(before, after), /Question order differs/);
  });
}
