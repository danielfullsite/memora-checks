// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import test from "node:test";
import { check, pineconeToCases } from "memora-checks";

const first = [{ id: "shipping", score: 0.9 }, { id: "returns", score: 0.8 }];

test("Pinecone exports the first ID from each response and keeps empty lists", () => {
  const results = [{ matches: first }, [{ id: "contact" }], { matches: [] }, []];
  assert.deepEqual(
    pineconeToCases(results, ["returns", "contact", null, null], {
      questions: [" First ", "Second", "Third", "Fourth"],
    }),
    [
      { question: "First", expected: "returns", actual: "shipping" },
      { question: "Second", expected: "contact", actual: "contact" },
      { question: "Third", expected: null, actual: null },
      { question: "Fourth", expected: null, actual: null },
    ],
  );
});

test("Pinecone rejects malformed responses and any match missing its ID", () => {
  const options = { questions: ["First"] };
  assert.throws(() => pineconeToCases(null, ["returns"], options), /one per query/);
  for (const response of [{}, { matches: null }, { matches: [null] }, { matches: [[]] }]) {
    assert.throws(() => pineconeToCases([response], ["returns"], options), /list of matches/);
  }
  for (const match of [{ score: 0.7 }, { id: null }]) {
    assert.throws(
      () => pineconeToCases([[...first, match]], ["returns"], options),
      /Every Pinecone match needs an id/,
    );
  }
});

test("Pinecone uses shared length and pairing checks", () => {
  const results = [first, []];
  const expected = ["shipping", null];
  assert.throws(() => pineconeToCases(results, ["shipping"], { questions: ["First", "Second"] }), /Provide one expected ID/);
  assert.throws(() => pineconeToCases(results, expected, { questions: ["First"] }), /Provide one question/);

  const baseline = pineconeToCases(results, expected, { questions: ["First", "Second"] });
  const reordered = pineconeToCases(results, expected, { questions: ["Second", "First"] });
  assert.equal(check(baseline, baseline).passed, true);
  assert.throws(() => check(baseline, reordered), /Question order differs/);
});
