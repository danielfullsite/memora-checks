// SPDX-License-Identifier: Apache-2.0
// Keep the layout and styles in sync with python/memora_checks/ranked.py.

export const style = `
:root{--ink:#1c1c1c;--muted:#6b6b6b;--line:#e3e3e3;--worse:#b3261e;--better:#1b6e3a;--mark:#fff3b0;--bg:#fafaf8}
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg);margin:0;padding:32px 24px;max-width:1100px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 10px}
.sub{color:var(--muted);margin:0 0 18px}
.counts{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.counts div{border:1px solid var(--line);border-radius:8px;padding:8px 12px;background:#fff;min-width:96px}
.counts b{display:block;font-size:20px}.counts span{color:var(--muted);font-size:13px}
.worse b{color:var(--worse)}.better b{color:var(--better)}
.case{border:1px solid var(--line);border-left:4px solid var(--line);border-radius:8px;background:#fff;padding:12px 14px;margin:10px 0}
.case.worse,.case.mixed{border-left-color:var(--worse)}.case.better{border-left-color:var(--better)}.case.lower{border-left-color:#c77d00}
.case h3{margin:0 0 2px;font-size:15px;font-weight:600}.case .why{color:var(--muted);font-size:13px;margin:0 0 10px}
.tag{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;padding:2px 6px;border-radius:4px;background:#eee;margin-right:8px;vertical-align:middle}
.worse .tag,.mixed .tag{background:#fbe4e2;color:var(--worse)}.better .tag{background:#dff1e4;color:var(--better)}.lower .tag{background:#fdebd0;color:#8a5600}
.side{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.side h4{margin:0 0 6px;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
ol{margin:0;padding-left:26px}li{padding:2px 4px;border-radius:4px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px}
li.hit{background:var(--mark)}li.gone{color:var(--muted);text-decoration:line-through}.none{color:var(--muted);font-style:italic}
.exp{font-size:13px;color:var(--muted);margin:8px 0 0}
table{border-collapse:collapse;width:100%;background:#fff;font-size:13px}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f1f1ef;font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
details{margin-top:12px}summary{cursor:pointer;color:var(--muted)}
footer{color:var(--muted);font-size:12px;margin-top:40px}
`;

const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;" };
export const escape = (value) => value.replace(/[&<>"']/g, (character) => entities[character]);
const recall = (value) => (Number.isInteger(value) ? value.toFixed(1) : String(value));

function list(items, targets, other, k) {
  if (!items.length) return '<p class="none">nothing returned</p>';
  const otherTop = new Set(other.slice(0, k));
  const rows = items.slice(0, k).map((source, index) => {
    const cls = targets.has(source) ? "hit" : !targets.size && !otherTop.has(source) ? "gone" : "";
    return `<li class="${cls}" title="rank ${index + 1}">${escape(source ?? "None")}</li>`;
  });
  const more = items.length > k ? `<p class="none">+ ${items.length - k} beyond k</p>` : "";
  return `<ol>${rows.join("")}</ol>${more}`;
}

const where = (rank) => (rank ? `rank ${rank}` : "not returned");

function why(kind, row) {
  const reasons = [];
  if (row.abstain) reasons.push("should abstain, now returns a source");
  for (const { source, before, after } of row.lost)
    reasons.push(source === "(hit)" ? "a hit before, a miss now" : `lost ${source} (${where(before)} → ${where(after)})`);
  for (const { source, before, after } of row.found)
    reasons.push(`found ${source} (${where(before)} → ${where(after)})`);
  for (const { source, before, after } of row.lower)
    reasons.push(`${source} moved rank ${before} → ${after}`);
  return escape(reasons.join("; ") || kind);
}

function comparison(kind, row, expected, before, after, k) {
  const targets = new Set(expected);
  const beforeIds = before.get(row.id)?.retrieved ?? [];
  const afterIds = after.get(row.id)?.retrieved ?? [];
  const heading = `<h3><span class="tag">${kind}</span>${escape(row.id)}</h3>`;
  const sides = '<div class="side">' +
    `<div><h4>before</h4>${list(beforeIds, targets, afterIds, k)}</div>` +
    `<div><h4>after</h4>${list(afterIds, targets, beforeIds, k)}</div></div>`;
  if (kind === "changed") return `<div class="case">${heading}${sides}</div>`;
  const note = expected.length ? `<p class="exp">expected: ${escape(expected.join(", "))}</p>` : "";
  return `<div class="case ${kind}">${heading}<p class="why">${why(kind, row)}</p>${sides}${note}</div>`;
}

function agreedRank(runs, key, targets) {
  const ranks = new Set(runs.map((run) => run.get(key).retrieved.findIndex((id) => targets.has(id)) + 1));
  return ranks.size === 1 ? [...ranks][0] || "" : "";
}

export function htmlReport(result, before, after, title = "Retrieval comparison") {
  const { k } = result;
  const runs = [...before, ...after];
  const expected = (key) => runs.map((run) => run.get(key)?.expected).find((ids) => ids != null) ?? [];
  const kinds = ["worse", "better", "mixed", "lower"];
  const labels = [];
  if (result.scored)
    labels.push(`recall@${k}: ${recall(result.recall_before)} before, ${recall(result.recall_after)} after (${result.scored} questions)`);
  if (result.runs) labels.push(`${result.runs[0]} runs before, ${result.runs[1]} after`);

  const counts = kinds.map((kind) => `<div class="${kind}"><b>${result[kind].length}</b><span>${kind}</span></div>`);
  if (result.unlabeled)
    counts.push(`<div><b>${result.changed.length}</b><span>of ${result.unlabeled} unlabeled changed</span></div>`);
  for (const kind of ["unstable", "new", "gone"])
    if (result[kind]?.length) counts.push(`<div><b>${result[kind].length}</b><span>${kind}</span></div>`);

  const status = new Map();
  const labeled = [];
  for (const kind of ["worse", "mixed", "lower", "better"])
    for (const row of result[kind]) {
      status.set(row.id, kind);
      labeled.push(comparison(kind, row, expected(row.id), before[0], after[0], k));
    }
  const unlabeled = result.changed.map((row) => {
    status.set(row.id, "changed");
    return comparison("changed", row, [], before[0], after[0], k);
  });

  const rows = [];
  const unstable = new Set(result.unstable);
  for (const [key, { abstain }] of before[0]) {
    if (!after[0].has(key)) continue;
    const targets = new Set(expected(key));
    const state = status.get(key) ?? (unstable.has(key) ? "unstable" : targets.size || abstain ? "same" : "");
    const ranks = [agreedRank(before, key, targets), agreedRank(after, key, targets)];
    rows.push(`<tr><td>${escape(key)}</td><td>${state}</td><td class=n>${ranks[0]}</td><td class=n>${ranks[1]}</td></tr>`);
  }

  return [
    `<!doctype html><html lang=en><meta charset=utf-8><title>${escape(title)}</title><style>${style}</style><body>`,
    `<h1>${escape(title)}</h1>`,
    `<p class="sub">${labels.join(" · ") || "no scored questions"}</p>`,
    `<div class="counts">${counts.join("")}</div>`,
    labeled.length ? `<h2>Questions that changed</h2>${labeled.join("")}` : "",
    unlabeled.length ? `<h2>Unlabeled questions whose first ${k} results changed</h2>${unlabeled.join("")}` : "",
    labeled.length || unlabeled.length ? "" : "<h2>No question changed</h2>",
    `<details><summary>All ${rows.length} questions</summary><table><tr><th>question</th><th>status</th>`,
    `<th>first relevant rank before</th><th>after</th></tr>${rows.join("")}</table></details>`,
    "<footer>memora-checks · highlighted = a relevant source · struck = left the top k</footer></body></html>",
  ].join("");
}
