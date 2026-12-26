// SPDX-License-Identifier: Apache-2.0
import { evaluate } from "./evaluate.js";
import { compareReports } from "./paired.js";

function toCases(results, expected, questions, firstId) {
  if (!Array.isArray(expected) || expected.length !== results.length)
    throw new TypeError("Provide one expected ID or null per query.");
  if (!Array.isArray(questions) || questions.length !== results.length)
    throw new TypeError("Provide one question per query.");

  const report = evaluate(Array.from(results, (result, index) => ({
    question: questions[index],
    expected: expected[index],
    actual: firstId(result),
  })));
  // Apply the same required-question and duplicate checks as the SDK.
  compareReports(report, report);
  return report.cases.map(({ question, expected, actual }) => ({
    question: question.trim(), expected, actual,
  }));
}

/** Export the first hit from each Qdrant query's point list. */
export function qdrantToCases(results, expected, { questions } = {}) {
  if (!Array.isArray(results))
    throw new TypeError("Expected a list of Qdrant results, one per query.");
  return toCases(results, expected, questions, (result) => {
    const points = Array.isArray(result) ? result : result?.points;
    if (!Array.isArray(points))
      throw new TypeError("Expected a list of Qdrant points per query.");
    for (const point of points) {
      if (!point || typeof point !== "object" || Array.isArray(point) || !Object.hasOwn(point, "id"))
        throw new TypeError("Every Qdrant point needs an id.");
    }
    return points.length ? points[0].id : null;
  });
}

/** Export the first hit from each ID list in a Chroma query result. */
export function chromaToCases(result, expected, { questions } = {}) {
  const ids = result?.ids;
  if (!Array.isArray(ids))
    throw new TypeError("Expected Chroma query results with a list of ID lists in 'ids'.");
  return toCases(ids, expected, questions, (hits) => {
    if (!Array.isArray(hits))
      throw new TypeError("Expected Chroma query results with a list of ID lists in 'ids'.");
    return hits.length ? hits[0] : null;
  });
}

/** Export the first hit from each LlamaIndex query's NodeWithScore list. */
export function llamaindexToCases(results, expected, { questions } = {}) {
  if (!Array.isArray(results))
    throw new TypeError("Expected a list of LlamaIndex results, one per query.");
  return toCases(results, expected, questions, (hits) => {
    if (!Array.isArray(hits))
      throw new TypeError("Expected a list of LlamaIndex hits for each query.");
    if (!hits.length) return null;
    const node = hits[0]?.node;
    const id = node?.id_ ?? node?.node_id;
    if (id == null) throw new TypeError("The first LlamaIndex hit needs a node ID.");
    return id;
  });
}
