// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import test from "node:test";
import { check, weaviateToCases } from "memora-checks";

const first = "00000000-0000-0000-0000-000000000001";
const second = "00000000-0000-0000-0000-000000000002";

test("Weaviate exports the first UUID and records an empty hit list as null", () => {
  const results = [[{ uuid: first, properties: {} }, { uuid: second, properties: {} }], []];
  assert.deepEqual(
    weaviateToCases(results, [second, null], { questions: [" First ", "Second"] }),
    [
      { question: "First", expected: second, actual: first },
      { question: "Second", expected: null, actual: null },
    ],
  );
});

test("Weaviate reads a custom ID from the first object's properties and normalizes it", () => {
  const results = [
    [{ uuid: first, source_id: "ignored", properties: { source_id: 7 } }, {}],
    [],
    [{ properties: { source_id: " returns " } }],
  ];
  assert.deepEqual(
    weaviateToCases(results, ["7", null, "returns"], {
      questions: ["First", "Second", "Third"], idKey: "source_id",
    }),
    [
      { question: "First", expected: "7", actual: "7" },
      { question: "Second", expected: null, actual: null },
      { question: "Third", expected: "returns", actual: "returns" },
    ],
  );
});

test("Weaviate rejects invalid outer lists, malformed objects and missing first IDs", () => {
  const options = { questions: ["First"] };
  for (const value of [null, {}, "not a list"])
    assert.throws(() => weaviateToCases(value, [first], options), /list of Weaviate results/);
  for (const objects of [null, { uuid: first }, [null], [[]], [new Date(0)], [Object.setPrototypeOf([], null)], [{ uuid: first }, null], Array(1)])
    assert.throws(() => weaviateToCases([objects], [first], options), /list of objects/);
  for (const obj of [{}, { uuid: null }, { uuid: undefined }, { properties: { uuid: first } }])
    assert.throws(() => weaviateToCases([[obj]], [first], options), /first Weaviate object needs an ID.*uuid/);
  for (const properties of [null, {}, [], "source_id", { source_id: null }])
    assert.throws(
      () => weaviateToCases([[{ uuid: first, source_id: first, properties }]], [first], {
        ...options, idKey: "source_id",
      }),
      /first Weaviate object needs an ID.*source_id/,
    );
  // A later matching result must not hide a missing first ID.
  assert.throws(() => weaviateToCases([[{}, { uuid: first }]], [first], options), /first Weaviate object needs an ID/);
});

test("Weaviate rejects empty or non-string ID keys and invalid IDs with shared normalization", () => {
  for (const idKey of ["", null, 2, {}])
    assert.throws(() => weaviateToCases([[{ uuid: first }]], [first], { questions: ["First"], idKey }),
      /nonempty Weaviate ID key/);
  for (const uuid of ["", " ", true, 1.5, Number.MAX_SAFE_INTEGER + 1, {}, []])
    assert.throws(() => weaviateToCases([[{ uuid }]], [first], { questions: ["First"] }), /nonempty text ID/);
});

test("Weaviate requires all expected IDs and questions, and preserves their pairing", () => {
  const results = [[{ uuid: first }], []];
  const expected = [first, null];
  assert.throws(() => weaviateToCases(results, expected), /Provide one question/);
  assert.throws(() => weaviateToCases(results, expected, { questions: null }), /Provide one question/);
  assert.throws(() => weaviateToCases(results, expected, { questions: ["First"] }), /Provide one question/);
  assert.throws(() => weaviateToCases(results, [first], { questions: ["First", "Second"] }), /Provide one expected ID/);
  assert.throws(() => weaviateToCases(results, expected, { questions: ["First", " "] }), /Every case needs a question/);
  assert.throws(() => weaviateToCases(results, expected, { questions: ["First", " First "] }), /Duplicate question/);

  const baseline = weaviateToCases(results, expected, { questions: ["First", "Second"] });
  const reordered = weaviateToCases(results, expected, { questions: ["Second", "First"] });
  assert.equal(check(baseline, baseline).passed, true);
  assert.throws(() => check(baseline, reordered), /Question order differs/);
});

test("Weaviate uses own mapping fields, including explicitly provided special keys", () => {
  const properties = Object.assign(Object.create(null), { source_id: -1 });
  assert.deepEqual(
    weaviateToCases([[{ properties }]], [-1], { questions: ["First"], idKey: "source_id" }),
    [{ question: "First", expected: "-1", actual: "-1" }],
  );
  for (const idKey of ["toString", "__proto__", "constructor"])
    assert.throws(() => weaviateToCases([[{ properties: {} }]], [first], { questions: ["First"], idKey }),
      /first Weaviate object needs an ID/);
  const own = JSON.parse('{"properties":{"__proto__":"synthetic"}}');
  assert.deepEqual(
    weaviateToCases([[own]], ["synthetic"], { questions: ["First"], idKey: "__proto__" }),
    [{ question: "First", expected: "synthetic", actual: "synthetic" }],
  );
});
