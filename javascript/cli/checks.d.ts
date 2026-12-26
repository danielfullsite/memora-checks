// SPDX-License-Identifier: Apache-2.0
/** Safe integers and nonempty strings are compared as trimmed, case-sensitive strings. */
export type NoteId = string | number | null;
export interface Label {
  question: string;
  category?: string | null;
  expected: NoteId;
}
export interface Case extends Label {
  actual: NoteId;
}
export interface Prediction {
  question: string;
  category?: string;
  expected: string | null;
  actual: string | null;
}
export interface CaseResult extends Prediction {
  /** One-based case number. */
  number: number;
  outcome: "rejected" | "hit" | "missed" | "unsupported" | "wrong";
}
export interface Counts {
  correct: number;
  /** Fraction, 0 to 1. */
  accuracy: number;
  answerable: number;
  hits: number;
  rejected: number;
}
export interface Report extends Counts {
  total: number;
  cases: CaseResult[];
}
export interface Comparison {
  total: number;
  wins: number;
  losses: number;
  unchanged: number;
  /** Signed difference in accuracy as a fraction. */
  delta: number;
  pValue: number;
  changes: {
    number: number;
    question: string;
    expected: string | null;
    before: string | null;
    after: string | null;
    won: boolean;
  }[];
}
export interface Options {
  /** Maximum number of newly incorrect cases, integer 0–100000. Default 0. */
  maxRegressions?: number;
  /** Minimum candidate accuracy in percent, integer 0–100. Default 0. */
  minAccuracy?: number;
  lang?: "en" | "es";
}
interface Decision {
  passed: boolean;
  maxRegressions: number;
  minAccuracy: number;
}
export interface CheckResult extends Decision {
  baseline: Report;
  candidate: Report;
  comparison: Comparison;
}
export interface Summary extends Decision {
  total: number;
  baseline: Counts;
  candidate: Counts;
  fixes: number;
  regressions: number;
  unchanged: number;
  delta: number;
  pValue: number;
}
/** Both reports and the list of changes include case data. */
export function check(
  baselineRows: readonly Case[],
  candidateRows: readonly Case[],
  options?: Options,
): CheckResult;
/** Keep aggregate fields only. */
export function summarize(result: CheckResult): Summary;
export type Retrieve = (
  question: string,
  context: { category: string | undefined; index: number },
) => NoteId | PromiseLike<NoteId>;
/** Run one retrieval at a time in input order. The callback receives a zero-based index. */
export function collect<T extends Label>(
  rows: readonly T[],
  retrieve: Retrieve,
  options?: Pick<Options, "lang">,
): Promise<Prediction[]>;

/** Export the first hit per Qdrant query, using null for empty point lists. */
export function qdrantToCases<T extends { readonly id: NoteId }>(
  results: readonly (readonly T[] | { readonly points: readonly T[] })[],
  expected: readonly NoteId[],
  options: { questions: readonly string[] },
): Prediction[];
type PineconeMatch = { readonly id: NonNullable<NoteId> };
/** Export the first hit per Pinecone query, using null for empty match lists. */
export function pineconeToCases<
  T extends readonly (readonly PineconeMatch[] | { readonly matches: readonly PineconeMatch[] })[],
>(
  responses: T,
  expected: readonly NoteId[],
  options: { questions: readonly string[] },
): Prediction[];
/** Export the first hit per Chroma query, using null for empty ID lists. */
export function chromaToCases<T extends { readonly ids: readonly (readonly NoteId[])[] }>(
  result: T,
  expected: readonly NoteId[],
  options: { questions: readonly string[] },
): Prediction[];

type LlamaIndexHit = {
  readonly node:
    | { readonly id_: NonNullable<NoteId> }
    | { readonly node_id: NonNullable<NoteId> };
};
/** Export the first hit per LlamaIndex query, using null for an empty hit list. */
export function llamaindexToCases<T extends readonly (readonly LlamaIndexHit[])[]>(
  results: T,
  expected: readonly NoteId[],
  options: { questions: readonly string[] },
): Prediction[];

/** Export the first hit per Weaviate query, using null for an empty object list.
 * By default the first object's uuid is used; idKey selects a field in properties instead.
 */
export function weaviateToCases(
  results: readonly (readonly Readonly<Record<string, unknown>>[])[],
  expected: readonly NoteId[],
  options: { questions: readonly string[]; idKey?: string },
): Prediction[];

export type IntegrityDecision = "PASS"|"HOLD"|"BLOCK";
export declare function integrity(input:unknown): {version:1, decision:IntegrityDecision, reasons:string[], rows:Array<{number:number,decision:IntegrityDecision,reasons:string[],oldRank:number|null,newRank:number|null}>};
