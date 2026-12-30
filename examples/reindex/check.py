"""Offline retrieval checks. Standard library only. No uploads or telemetry."""
import argparse
import json
import sys
from pathlib import Path


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def load(path):
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=reject_duplicate_keys)
    if not isinstance(data, list) or not data:
        raise ValueError
    result = {}
    for row in data:
        if not isinstance(row, dict) or set(row) - {"case", "required", "forbidden", "retrieved", "anchors_valid"}:
            raise ValueError
        key = row["case"]
        groups = [row.get("required", []), row.get("forbidden", []), row["retrieved"]]
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError
        for ids in groups:
            if not isinstance(ids, list) or any(not isinstance(i, str) or not i.strip() or i.strip()!=i for i in ids):
                raise ValueError
        required, forbidden, ranked = groups
        if not (required or forbidden) or set(required).intersection(forbidden):
            raise ValueError
        if type(row.get("anchors_valid", True)) is not bool:
            raise ValueError
        result[key] = (set(required), set(forbidden), ranked, row.get("anchors_valid"))
    return result


def evaluate(rows, k):
    statuses = {}
    for key, (required, forbidden, ranked, valid) in rows.items():
        found = set(ranked[:k])
        statuses[key] = (bool(required - found), bool(forbidden & found), valid is False)
    return statuses


def report(rows, k, previous=None):
    current = evaluate(rows, k)
    out = dict(cases=len(rows), k=k, passing=sum(not any(v) for v in current.values()))
    for i, name in enumerate(("missing", "stale", "invalid_anchor")):
        out[name] = sum(v[i] for v in current.values())
    if previous is not None:
        if rows.keys() != previous.keys() or any(
            rows[q][:2] != previous[q][:2] or (rows[q][3] is None) != (previous[q][3] is None)
            for q in rows
        ):
            raise ValueError
        old = evaluate(previous, k)
        out["regressions"] = sum(not any(old[q]) and any(current[q]) for q in rows)
        out["fixes"] = sum(any(old[q]) and not any(current[q]) for q in rows)
        for i, name in enumerate(("missing", "stale", "invalid_anchor")):
            out[f"new_{name}"] = sum(not old[q][i] and current[q][i] for q in rows)
            out[f"resolved_{name}"] = sum(old[q][i] and not current[q][i] for q in rows)
        out["lost_evidence_cases"] = sum(
            bool((rows[q][0] & set(previous[q][2][:k])) - set(rows[q][2][:k])) for q in rows
        )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--k", type=int, required=True)
    args = parser.parse_args()
    try:
        if args.k < 1:
            raise ValueError
        result = report(load(args.current), args.k, load(args.before) if args.before else None)
    except (ValueError, KeyError, OSError, TypeError):
        print("Invalid input. Check files, k, labels, case IDs and anchor fields.", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return int(result["passing"] != result["cases"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--integrity"]:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
        from memora_checks import integrity
        try:
            data = json.loads(Path(sys.argv[2]).read_text(encoding="utf8")) if len(sys.argv)==3 else None
        except (ValueError, OSError, RecursionError):
            data = None
        report = integrity(data)
        print(json.dumps(report))
        sys.exit({"PASS": 0, "BLOCK": 1, "HOLD": 2}[report["decision"]])
    sys.exit(main())
