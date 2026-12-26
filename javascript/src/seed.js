// SPDX-License-Identifier: Apache-2.0
// Keep input formats, selection and privacy filters in sync with python/memora_checks/seed.py.
import { readFile, writeFile } from "node:fs/promises";
import { basename, extname } from "node:path";
import { parseArgs } from "node:util";

const ASKED = [
  "question", "query", "q", "text", "prompt", "query_text", "search_query", "user_query", "query_str",
  "user_question", "input", "message", "content",
];
const PERSONAL = new RegExp([
  String.raw`[\p{L}\p{N}_.+-]+@[\p{L}\p{N}_-]+\.[\p{L}\p{N}_.-]+`,
  String.raw`\+?\p{Nd}[\p{Nd}\s().-]{7,}\p{Nd}|\p{Nd}{6,}|https?://\S*\?\S+`,
  String.raw`\b[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}\b`,
  String.raw`(?<![A-Za-z0-9])[a-z_]*(?:api[_ -]?key|token|secret|password|passwd|bearer|authorization|credential)s?` +
    String.raw`(?:["']?\s*[:=]\s*["']?(?:(?:basic|bearer)\s+)?|\s+(?:is|was|basic|bearer)\s*[:=]?\s+)\S{4,}`,
  String.raw`(?<![A-Za-z0-9])(?:bearer|basic)\s+(?=\S*\p{Nd}|\S*[a-z]\S*[A-Z]|\S*[A-Z]\S*[a-z])\S{12,}`,
  String.raw`(?<![A-Za-z0-9])(?:sk|pk|rk|ghp|gho|ghs|ghu|ghr|hf|gsk|pcsk|xox[abprs]|github_pat)[-_][A-Za-z0-9_-]{10,}`,
  String.raw`(?<![A-Za-z0-9])(?:AIza[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{12,}|ASIA[A-Z0-9]{12,}|eyJ[A-Za-z0-9_-]{15,})`,
].join("|"), "iu");

function texts(rows, field) {
  const names = field ? [field] : ASKED;
  const questions = [];
  for (const row of rows) {
    if (typeof row === "string") questions.push(row);
    else if (row && typeof row === "object" && !Array.isArray(row)) {
      const name = names.find((name) => Object.hasOwn(row, name) && typeof row[name] === "string");
      if (name !== undefined) questions.push(row[name]);
      else if (field) throw new Error(`a row has no text in ${JSON.stringify(field)}`);
    }
  }
  return questions;
}

function parseJson(text, where) {
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`invalid JSON ${where}`);
  }
}

function* delimited(text, delimiter) {
  let row = [], field = "", quoted = false;
  for (let index = 0; index < text.length; index++) {
    const char = text[index];
    if (quoted) {
      if (char !== '"') field += char;
      else if (text[index + 1] === '"') {
        field += '"';
        index++;
      } else quoted = false;
    } else if (char === '"' && !field) quoted = true;
    else if (char === delimiter || char === "\n") {
      if (char !== "\n" || row.length || field) row.push(field);
      field = "";
      if (char === "\n") {
        yield row;
        row = [];
      }
    } else field += char;
  }
  if (row.length || field || quoted || (text.length && !text.endsWith("\n"))) yield [...row, field];
}

function columns(text, delimiter, field, name) {
  const rows = delimited(text, delimiter);
  const { value: header } = rows.next();
  if (!header?.length) return [];
  if (delimiter === "," && header.length === 1 && header[0].includes(";")) {
    return columns(text, ";", field, name);
  }
  const names = field ? [field] : ASKED;
  const key = names.find((name) => header.includes(name));
  if (key === undefined) throw new Error(`no column named ${names.join(" or ")} in ${name}; pass --field`);
  const index = header.lastIndexOf(key);
  const questions = [];
  for (const row of rows) if (row[index]) questions.push(row[index]);
  return questions;
}

export async function read(path, field) {
  const content = new TextDecoder("utf-8", { fatal: true }).decode(await readFile(path)).replace(/\r\n?/g, "\n");
  const suffix = extname(path).toLowerCase();
  const lines = content.split(/[\n\v\f\u001c-\u001e\u0085\u2028\u2029]/);
  if (!lines.at(-1)) lines.pop();
  if (suffix === ".jsonl" || (suffix === ".json" && content.trim().includes("\n") && content.trimStart().startsWith("{"))) {
    return texts(lines.flatMap((line, index) => line.trim() ? [parseJson(line, `on line ${index + 1}`)] : []), field);
  }
  if (suffix === ".json") {
    let rows = parseJson(content, "in the input file");
    if (rows && typeof rows === "object" && !Array.isArray(rows)) rows = Object.values(rows).find(Array.isArray) ?? [];
    if (!Array.isArray(rows)) throw new Error("the JSON file holds no list of rows");
    return texts(rows, field);
  }
  if (suffix === ".csv" || suffix === ".tsv") return columns(content, suffix === ".csv" ? "," : "\t", field, basename(path));
  return lines;
}

function fold(text) {
  // Per-character casing keeps Greek sigma independent of position. Unicode
  // case folding preserves dotless i and uses uppercase for Cherokee.
  return Array.from(text, (character) => {
    if (character === "ı") return character;
    if (character === "ẞ") return "ss";
    const upper = character.toUpperCase();
    return /[\u13a0-\u13f5]/u.test(upper) ? upper : upper.toLowerCase();
  }).join("");
}

function byCodePoint(a, b) {
  const left = [...a], right = [...b];
  for (let index = 0; index < Math.min(left.length, right.length); index++)
    if (left[index] !== right[index]) return left[index].codePointAt(0) - right[index].codePointAt(0);
  return left.length - right.length;
}

function rankings(queries, minAsked) {
  const seen = new Map();
  for (const raw of queries) {
    const question = String(raw).replace(/[\p{White_Space}\u001c-\u001f]+/gu, " ").replace(/^ | $/g, "");
    const length = [...question].length;
    if (length < 5 || length > 300 || PERSONAL.test(question)) continue;
    const key = fold(question).replace(/[?!. ]+$/, "");
    if ([...key].length < 4) continue;
    if (seen.has(key)) seen.get(key).asked++;
    else seen.set(key, { question, asked: 1, length });
  }
  return [...seen].filter(([, item]) => item.asked >= minAsked).sort(([, a], [, b]) =>
    b.asked - a.asked || b.length - a.length || byCodePoint(a.question, b.question));
}

function select(ranked, count) {
  const chosen = new Set(), openings = new Map();
  for (const [key] of ranked) {
    const opening = key.split(" ").slice(0, 2).join(" ");
    const used = openings.get(opening) ?? 0;
    if (used >= 2) continue;
    openings.set(opening, used + 1);
    chosen.add(key);
    if (chosen.size === count) break;
  }
  for (const [key] of ranked) {
    if (chosen.size === count) break;
    chosen.add(key);
  }
  const byKey = new Map(ranked);
  return [...chosen].map((key) => {
    const { question, asked } = byKey.get(key);
    return { question, asked };
  });
}

function validate(count, minAsked) {
  if (![count, minAsked].every((number) => Number.isSafeInteger(number) && number >= 1))
    throw new Error("count and min_asked must be at least 1");
}

export function pick(queries, count = 10, minAsked = 2) {
  validate(count, minAsked);
  return select(rankings(queries, minAsked), count);
}

export async function main(args) {
  try {
    const { positionals, values } = parseArgs({
      args, allowPositionals: true,
      options: {
        count: { type: "string", default: "10" },
        "min-asked": { type: "string", default: "2" },
        field: { type: "string" },
        out: { type: "string" },
        help: { type: "boolean", short: "h" },
      },
    });
    const usage = "Usage: memora-checks seed LOG [--count N] [--min-asked N] [--field NAME] [--out PATH]";
    if (values.help) {
      console.log(usage);
      return 0;
    }
    if (positionals.length !== 1) throw new Error(usage);
    const [log] = positionals;
    const [count, minAsked] = [values.count, values["min-asked"]].map((value) =>
      /^[+-]?\d+$/.test(value.trim()) ? Number(value) : NaN);
    validate(count, minAsked);
    const questions = await read(log, values.field);
    const ranked = rankings(questions, minAsked);
    const picked = select(ranked, count);
    const range = picked.length ? ` (asked ${picked[0].asked} to ${picked.at(-1).asked} times)` : "";
    console.error(`${questions.length} queries read, ${Math.min(ranked.length, 100_000)} distinct after dropping what looks personal or asked once, ${picked.length} picked${range}`);
    if (!picked.length) {
      console.error(`Nothing usable in ${log}. Each row needs a text under one of: ${ASKED.slice(0, 4).join(", ")}, or pass --field. A question asked only once is left out unless you pass --min-asked 1.`);
      return 2;
    }
    const output = picked.map(({ question }) => question + "\n").join("");
    if (values.out) {
      await writeFile(values.out, output, "utf8");
      console.error(`wrote ${values.out}. Read it, then: memora-checks init --questions ${values.out}`);
    } else process.stdout.write(output);
    return 0;
  } catch (error) {
    console.error(`Cannot continue: ${error.message}`);
    return 2;
  }
}
