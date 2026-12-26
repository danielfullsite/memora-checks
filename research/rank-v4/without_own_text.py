"""Recount the crossings of position 3 after dropping each ArguAna query's own text.

Python 3.11+ standard library. Run from research/rank-v4. It reads the frozen rankings and
applies the same rule as score.py, once to the lists as published and once without the document
whose ID is the query's own.
"""
from score import ARMS, CORPORA, hits, load


def crossings(arm, drop_own):
    same = lost = gained = 0
    for corpus in CORPORA:
        rows, data = load(corpus)
        for row in rows:
            own = row["id"] if drop_own and corpus == "arguana" else None
            gold = set(row["gold"])
            before, after = (hits([d for d in ids[:10] if d != own], gold)
                             for ids in (row["before"], data[row["id"]][arm]))
            if before and before.keys() == after.keys():
                old, new = min(before.values()), min(after.values())
                same += 1
                lost += old <= 3 < new
                gained += new <= 3 < old
    return dict(same=same, out3=lost, in3=gained)


for arm in ARMS:
    print(arm, "as published", crossings(arm, False), "own text dropped", crossings(arm, True))
