"""Local rank adapters. Only emit opaque query keys and hit positions."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def row(identity, rank, k):
    if not 1 <= k <= 100 or rank is not None and not 1 <= rank <= k:
        raise ValueError("Invalid rank or cutoff")
    hits = [] if rank is None else ["other"] * (rank - 1) + ["hit"]
    return dict(id=identity, relevant=["hit"], retrieved=hits, k=k)


def oncall(text, questions):
    # Only the normal tuning report. Never read per-question holdout lines.
    head, sep, _ = text.partition("right passage in the top ")
    match = re.match(r"(\d+)(?: plus up to (\d+) same-document sections)?: (\d+)/(\d+) =", _)
    if not sep or not match:
        raise ValueError("Missing tuning summary")
    k, extra, found, count = map(int, match.groups("0"))
    expected = {q["id"]: q for q in questions if q["kind"] == "answerable" and not q["held_out"]}
    result = {}
    for line in head.splitlines():
        m = re.match(r"^  (\S+)\s+(?:found at rank (\d+)  \[score |MISSED \(best: )", line)
        if not m:
            continue
        name, rank = m.groups()
        if name in result or name not in expected:
            raise ValueError("Unexpected, duplicate or held-out ID")
        q = expected[name]
        result[name] = row(key(name, q["question"], q["sources"], k, extra),
                           int(rank) if rank else None, k + extra)
    if (not result or result.keys() != expected.keys() or len(result) != count
            or sum(bool(r["retrieved"]) for r in result.values()) != found):
        raise ValueError("Incomplete or inconsistent tuning report")
    return list(result.values())


def evidence(log, k):
    meta = log["eval"]["metadata"]
    if log["status"] != "success" or meta["stage"] != "retrieval":
        raise ValueError("Expected a successful retrieval log")
    seen, result = set(), []
    for sample in log["samples"]:
        sid = str(sample["id"])
        if sid in seen or sample.get("error"):
            raise ValueError("Repeated or failed sample")
        seen.add(sid)
        data = sample["metadata"]
        if data["kind"] == "negative":
            continue
        chunks = data["chunks"]
        quotes = data["evidence"]
        if not isinstance(chunks, list) or not all(isinstance(x, str) for x in chunks):
            raise ValueError("Invalid chunks")
        if not isinstance(quotes, list) or not quotes or not all(isinstance(q, str) and q.strip() for q in quotes):
            raise ValueError("Missing evidence")
        for i, quote in enumerate(quotes):
            rank = next((j for j, chunk in enumerate(chunks[:k], 1) if quote in chunk), None)
            result.append(row(key(meta["dataset"], meta["dataset_hash"], sid, i, quote), rank, k))
    if not result:
        raise ValueError("No scorable evidence")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["oncall", "evidence"])
    p.add_argument("report", type=Path)
    p.add_argument("--questions", type=Path, default=Path("evals/questions.jsonl"))
    p.add_argument("--k", type=int)
    args = p.parse_args()
    if args.mode == "oncall":
        questions = [json.loads(line) for line in args.questions.read_text().splitlines() if line.strip()]
        rows = oncall(args.report.read_text(), questions)
    else:
        if args.k is None:
            p.error("Specify --k for evidence")
        if args.report.suffix == ".eval":
            from inspect_ai.log import read_eval_log
            log = read_eval_log(str(args.report)).model_dump(mode="json")
        else:
            log = json.loads(args.report.read_text())
        rows = evidence(log, args.k)
    print(json.dumps(rows))
