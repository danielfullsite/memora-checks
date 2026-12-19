"""Recompute paired Recall@5 from the saved rankings; standard library only."""
import json
from fractions import Fraction
from pathlib import Path


def summarize(rows):
    if not rows:
        raise ValueError("No queries")
    totals = {"before": Fraction(), "after": Fraction()}
    losses, gains = {}, {}
    for query, row in rows.items():
        relevant = set(row["relevant"])
        if not relevant:
            raise ValueError("A query has no positive judgments")
        hits = {name: relevant.intersection(row[name][:5]) for name in totals}
        for name in totals:
            totals[name] += Fraction(len(hits[name]), len(relevant))
        if hits["before"] - hits["after"]:
            losses[query] = sorted(hits["before"] - hits["after"])
        if hits["after"] - hits["before"]:
            gains[query] = sorted(hits["after"] - hits["before"])
    return {"queries": len(rows), **{name: str(value / len(rows))
            for name, value in totals.items()}, "lost": losses, "gained": gains}


if __name__ == "__main__":
    path = Path(__file__).with_name("ranks.json")
    print(json.dumps(summarize(json.loads(path.read_text(encoding="utf-8"))), indent=2))
