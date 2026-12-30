# SPDX-License-Identifier: Apache-2.0
"""Show new rank drops alongside recall. See README.md for the review policy."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ranked"))
from ranked_diff import compare, load


def review(reference, runs, k):
    """All snapshots use the same question IDs, each with one stable target."""
    if k < 1 or not reference or not runs:
        raise ValueError("Provide a reference, at least one run and a positive k.")
    if any(not targets or len(targets) != 1 or abstain
           for targets, _, abstain, _ in reference.values()):
        raise ValueError("Use one expected source per reference question.")

    previous = set()
    totals = []
    lines = []
    for number, current in enumerate(runs, 1):
        result = compare(reference, current, k)
        dropped = {item["id"] for item in result["lower"]}
        losses = sorted(item["id"] for item in result["worse"])
        new = sorted(dropped - previous)
        total = len(dropped)
        totals.append(total)
        verdict = "BLOCK" if losses else "PASS"
        lines.append(
            f"Run {number} | Recall@{k} {result['recall_after']:.4f} | "
            f"{len(new)} new, {total} lower | {verdict}"
        )
        if losses:
            lines.append("  Lost from top k: " + json.dumps(losses))
        if new:
            lines.append("  New rank drops: " + json.dumps(new))
        if len(totals) >= 3 and totals[-3] < totals[-2] < totals[-1]:
            lines.append("  Lower ranks grew twice: " + " -> ".join(map(str, totals[-3:])))
        previous = dropped
    return lines, bool(losses)


def sample(lower):
    return {key: (["target"], ["other", "target"] if key in lower else ["target", "other"],
                  False, None) for key in ("returns", "shipping", "warranty")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=2)
    parser.add_argument("files", nargs="*", help="Reference then runs, oldest to newest")
    args = parser.parse_args()
    try:
        if args.files:
            reference, *runs = [load(path) for path in args.files]
        else:
            reference = sample([])
            runs = [sample(keys) for keys in (
                ["returns"], ["returns", "shipping"], list(reference), list(reference)
            )]
        lines, blocked = review(reference, runs, args.k)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("\n".join(lines))
    return int(blocked)


if __name__ == "__main__":
    sys.exit(main())
