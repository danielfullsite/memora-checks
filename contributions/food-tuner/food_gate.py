"""Offline Food Finder #57 report contract. Inputs are upstream validator outputs."""
import json
import sys
from fractions import Fraction
from pathlib import Path


def ids(values):
    if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() == v and v for v in values):
        raise ValueError("Expected nonempty string IDs")
    return values


def index(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty array")
    keys = ids([row["id"] for row in rows])
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate query ID")
    return dict(zip(keys, rows))


def evaluate(gold, run):
    labels, results = index(gold), index(run)
    if labels.keys() != results.keys():
        raise ValueError("Incomplete or extra cases")
    ranked, recalls, reciprocal = [], [], []
    totals = dict(hard_filter_violations=0, ungrounded_facts=0, invalid_ids=0)
    for key, label in labels.items():
        row = results[key]
        relevant = set(ids(label["acceptable"]))
        if not relevant:
            raise ValueError("Use a separate abstention suite for empty labels")
        hits = ids(row["retrieved"])[:10]
        for metric in totals:
            if type(row[metric]) is not int or row[metric] < 0:
                raise ValueError("Missing or invalid validator result")
            totals[metric] += row[metric]
        recalls.append(Fraction(len(relevant.intersection(hits)), len(relevant)))
        reciprocal.append(next((1/i for i, hit in enumerate(hits, 1) if hit in relevant), 0))
        ranked.append(dict(id=key, relevant=sorted(relevant), retrieved=hits, k=10))
    recall = sum(recalls) / len(labels)
    passed = recall >= Fraction(9, 10) and not any(totals.values())
    return dict(passed=passed, queries=len(labels), recall10=float(recall),
                mrr10=sum(reciprocal)/len(labels), **totals), ranked


if __name__ == "__main__":
    try:
        if len(sys.argv) not in (3, 4):
            raise ValueError("Expected gold.json run.json [new-output.json]")
        summary, rows = evaluate(*(json.loads(Path(p).read_text()) for p in sys.argv[1:3]))
        if len(sys.argv) == 4:
            with open(sys.argv[3], "x") as stream:
                json.dump(rows, stream)
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit(2)
    print(json.dumps(summary))
    sys.exit(0 if summary["passed"] else 1)
