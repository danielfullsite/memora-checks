"""Recount rank-v5, rank-v6 and Study 02 without each ArguAna query's own text.

Python 3.11+ standard library. Run from the repository root:

    python research/without_own_text.py

It reads the frozen rankings and applies the same counts as each study, once to the lists as
published and once without the document whose ID is the query's own. The saved lists hold 20
documents, so the next one fills the place.
"""
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
CORPORA = ("scifact", "nfcorpus", "arguana", "scidocs", "fiqa")
SWAPS = (
    ("rank-v4", "dense", "rank-v5", ("l6_fp32", "l12", "bge", "mpnet")),
    ("rank-v5", "l6_fp32", "rank-v6", ("trunc256", "chunk64", "chunk128", "chunk256")),
)


def load(study, name):
    return json.loads((HERE / study / f"{name}.json").read_text())


def pairs(base, base_arm, study, arm, drop_own):
    """Yield corpus, judged IDs and the two saved lists of 20 for every query."""
    for corpus in CORPORA:
        old, new = load(base, corpus), load(study, corpus)
        for row in load("rank-v4", f"{corpus}.bm25"):
            own = row["id"] if drop_own and corpus == "arguana" else None
            yield (corpus, set(row["gold"]), *([d for d in run[row["id"]][name] if d != own]
                                               for run, name in ((old, base_arm), (new, arm))))


def ranks(ids, gold):
    return {d: p for p, d in enumerate(ids[:10], 1) if d in gold}


def measure(rows):
    hits = [(ranks(old, gold), ranks(new, gold), len(gold)) for _, gold, old, new in rows]
    first = [(min(a.values()), min(b.values())) for a, b, _ in hits if a and a.keys() == b.keys()]
    return dict(
        recall=[round(mean(len(h[i]) / h[2] for h in hits), 4) for i in (0, 1)],
        top1=sum(old[0] != new[0] for _, _, old, new in rows), same=len(first),
        down=sum(a < b for a, b in first), up=sum(a > b for a, b in first),
        out3=sum(a <= 3 < b for a, b in first), in3=sum(b <= 3 < a for a, b in first))


def smoke(rows):
    """Study 02's row for a change: binary hits in the first three, then exact sample risk."""
    sys.path.insert(0, str(HERE.parent / "lab/02-smoke-tests"))
    from study import minimum, outcomes

    hit = [(not gold.isdisjoint(old[:3]), not gold.isdisjoint(new[:3])) for _, gold, old, new in rows]
    n, before = len(hit), sum(a for a, _ in hit)
    lost, gained = sum(a and not b for a, b in hit), sum(b and not a for a, b in hit)
    return dict(before=before, lost=lost, gained=gained,
                outcomes20=[round(float(100 * p), 2) for p in outcomes(n, lost, gained, 20)],
                min95=minimum(n, lost), prior_min95=minimum(before, lost))


if __name__ == "__main__":
    for base, base_arm, study, arms in SWAPS:
        for arm in arms:
            for label, drop in (("as published", False), ("own text dropped", True)):
                rows = list(pairs(base, base_arm, study, arm, drop))
                print(study, arm, "|", label, "|", measure(rows))
                print("   arguana", measure([r for r in rows if r[0] == "arguana"]))
                if arm in ("l6_fp32", "mpnet"):
                    print("   study 02, top 3", smoke(rows))
